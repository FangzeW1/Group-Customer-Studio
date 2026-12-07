from itertools import product

import pytest

from bench_bolt import create_app
from bench_bolt.inquiries import (
    InquiryNotFoundError,
    InquiryValidationError,
    InvalidTransitionError,
    create_inquiry,
    get_inquiry,
    list_inquiries,
    update_status,
)

VALID_INTAKE = {
    "rider_label": "Synthetic Rider A",
    "bike_type": "city",
    "problem_description": "X",
}


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": tmp_path / "test.sqlite"})


def test_landing_page(app):
    with app.test_client() as client:
        response = client.get("/")
        assert response.status_code == 200
        assert b"Bench &amp; Bolt" in response.data
        assert b"Repair inquiries" in response.data
        assert client.get("/static/style.css").status_code == 200


def test_persistence_and_database_isolation(app, tmp_path):
    with app.app_context():
        assert list_inquiries() == []
        first = create_inquiry(**VALID_INTAKE)
        assert first == {
            **VALID_INTAKE, "id": first["id"], "preferred_day": None,
            "status": "Pending review", "needs_follow_up": False,
        }
        second_fields = {
            "rider_label": "  Rider O'Riley  ",
            "bike_type": "road",
            "problem_description": " " + "é" * 238 + " ",
            "preferred_day": " " * 39 + "X",
        }
        second = create_inquiry(**second_fields)
        assert second == {**second_fields, "id": second["id"], "status": "Pending review", "needs_follow_up": False}
        assert first["id"] < second["id"]
        accepted = update_status(first["id"], "Accepted")

    restarted_app = create_app(app.config)
    with restarted_app.app_context():
        assert list_inquiries() == [accepted, second]
        assert get_inquiry(first["id"]) == {**first, "status": "Accepted"}
        assert get_inquiry(second["id"]) == second

    isolated_app = create_app({"TESTING": True, "DATABASE": tmp_path / "isolated.sqlite"})
    with isolated_app.app_context():
        assert list_inquiries() == []


@pytest.mark.parametrize(("field", "value"), [
    ("rider_label", None), ("rider_label", ""), ("rider_label", " \t"),
    ("rider_label", 12), ("bike_type", None), ("bike_type", "hybrid"),
    ("bike_type", "City"), ("bike_type", "city "), ("bike_type", 12),
    ("problem_description", None), ("problem_description", ""),
    ("problem_description", " \n"), ("problem_description", "X" * 241),
    ("problem_description", 12), ("preferred_day", "X" * 41),
    ("preferred_day", 12),
])
def test_invalid_intake_creates_no_record(app, field, value):
    with app.app_context():
        existing = create_inquiry(**VALID_INTAKE)
        with pytest.raises(InquiryValidationError) as exc:
            create_inquiry(**{**VALID_INTAKE, field: value})
        assert set(exc.value.errors) == {field}
        assert list_inquiries() == [existing]


def test_optional_empty_preference_and_long_label(app):
    fields = {**VALID_INTAKE, "bike_type": "other", "rider_label": "R" * 300}
    with app.app_context():
        inquiry = create_inquiry(**fields, preferred_day="")
        assert inquiry["rider_label"] == fields["rider_label"]
        assert inquiry["preferred_day"] == ""


PATHS_TO_STATUS = {
    "Pending review": (),
    "Accepted": ("Accepted",),
    "Declined": ("Declined",),
    "Completed": ("Accepted", "Completed"),
}
ALLOWED = {
    ("Pending review", "Accepted"),
    ("Pending review", "Declined"),
    ("Accepted", "Completed"),
}


@pytest.mark.parametrize(("source", "target"), list(product(
    PATHS_TO_STATUS, (*PATHS_TO_STATUS, "Unknown", None)
)))
def test_transition_matrix(app, source, target):
    with app.app_context():
        inquiry_id = create_inquiry(**VALID_INTAKE)["id"]
        for step in PATHS_TO_STATUS[source]:
            update_status(inquiry_id, step)
        before = get_inquiry(inquiry_id)
        assert before["status"] == source

        if (source, target) in ALLOWED:
            expected = {**before, "status": target}
            assert update_status(inquiry_id, target) == expected
        else:
            expected = before
            with pytest.raises(InvalidTransitionError):
                update_status(inquiry_id, target)

        assert get_inquiry(inquiry_id) == expected


def test_missing_inquiry(app):
    with app.app_context():
        assert get_inquiry(999) is None
        with pytest.raises(InquiryNotFoundError):
            update_status(999, "Accepted")
        assert list_inquiries() == []
