"""HTTP checks for the coordinator's queue, detail, and status workflow."""

import re
import sqlite3
from html.parser import HTMLParser

import pytest
from markupsafe import escape
from werkzeug.security import generate_password_hash

from bench_bolt import create_app
from bench_bolt.inquiries import (
    create_inquiry, get_inquiry, list_inquiries, update_status, set_follow_up,
)


CREDENTIALS = {"username": "page-test-coordinator", "password": "page-test-password"}
VALID_INTAKE = {
    "rider_label": "Synthetic Rider Queue A",
    "bike_type": "city",
    "problem_description": "Brake cable slips under load.",
    "preferred_day": "Monday afternoon",
}


class PageControls(HTMLParser):
    """Read links and submitted status values without depending on CSS markup."""

    def __init__(self, html):
        super().__init__()
        self.links = []
        self.status_values = []
        self.follow_up_values = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        if tag in {"button", "input"} and attrs.get("name") == "status":
            self.status_values.append(attrs.get("value"))
        if tag in {"button", "input"} and attrs.get("name") == "needs_follow_up":
            self.follow_up_values.append(attrs.get("value"))


@pytest.fixture(scope="module")
def password_hash():
    return generate_password_hash(CREDENTIALS["password"], method="scrypt")


@pytest.fixture
def app(tmp_path, password_hash):
    return create_app({
        "TESTING": True,
        "DATABASE": tmp_path / "coordinator.sqlite",
        "SECRET_KEY": "synthetic-coordinator-page-test-secret-only",
        "COORDINATOR_USERNAME": CREDENTIALS["username"],
        "COORDINATOR_PASSWORD_HASH": password_hash,
    })


def csrf_token(response):
    match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
    assert match is not None, "The rendered page must supply a CSRF token."
    return match[1].decode()


def signed_in_client(app):
    client = app.test_client()
    response = client.post("/login", data={
        **CREDENTIALS,
        "csrf_token": csrf_token(client.get("/login")),
    })
    assert response.status_code == 303
    return client


def seed_inquiry(app, **overrides):
    with app.app_context():
        return create_inquiry(**{**VALID_INTAKE, **overrides})


def assert_saved_values(response, inquiry):
    html = response.get_data(as_text=True)
    for field in ("rider_label", "bike_type", "problem_description", "preferred_day", "status"):
        if inquiry[field] is not None and inquiry[field] != "":
            assert str(escape(inquiry[field])) in html
    return html


def test_empty_queue_and_landing_navigation(app):
    client = signed_in_client(app)
    assert "/inquiries" in PageControls(client.get("/").get_data(as_text=True)).links
    response = client.get("/inquiries")
    assert response.status_code == 200
    assert response.cache_control.no_store
    assert re.search(r"no (?:repair )?inquiries", response.get_data(as_text=True), re.I)
    assert PageControls(response.get_data(as_text=True)).status_values == []
    with app.app_context():
        assert list_inquiries() == []


def test_queue_shows_exact_saved_fields_oldest_first_and_detail_links(app):
    first = seed_inquiry(app)
    second = seed_inquiry(
        app, rider_label="Synthetic Rider Queue B", bike_type="road",
        problem_description="é" * 240, preferred_day="P" * 40,
    )
    client = signed_in_client(app)
    response = client.get("/inquiries")
    assert response.status_code == 200
    html = assert_saved_values(response, first)
    assert_saved_values(response, second)
    links = PageControls(html).links
    first_url = f"/inquiries/{first['id']}"
    second_url = f"/inquiries/{second['id']}"
    assert first_url in links and second_url in links
    assert links.index(first_url) < links.index(second_url)
    assert "Preferred day (not a confirmed appointment)" in html
    for inquiry in (first, second):
        detail = client.get(f"/inquiries/{inquiry['id']}")
        assert detail.status_code == 200
        assert_saved_values(detail, inquiry)
        assert "/inquiries" in PageControls(detail.get_data(as_text=True)).links


def test_detail_escapes_synthetic_content_without_changing_saved_values(app):
    inquiry = seed_inquiry(
        app, rider_label="  Synthetic <script>alert('label')</script>  ",
        problem_description="  <img src=x onerror=alert('problem')>\nCheck & repair.  ",
        preferred_day="  Monday <b>maybe</b>  ",
    )
    client = signed_in_client(app)
    for path in ("/inquiries", f"/inquiries/{inquiry['id']}"):
        response = client.get(path)
        assert response.status_code == 200
        html = assert_saved_values(response, inquiry)
        assert "<script>alert('label')</script>" not in html
        assert "<img src=x onerror=" not in html
        assert "<b>maybe</b>" not in html
    with app.app_context():
        assert get_inquiry(inquiry["id"]) == inquiry


@pytest.mark.parametrize("preferred_day", [None, ""])
def test_optional_preference_uses_unconfirmed_label_without_rendering_none(app, preferred_day):
    inquiry = seed_inquiry(app, preferred_day=preferred_day)
    client = signed_in_client(app)
    for path in ("/inquiries", f"/inquiries/{inquiry['id']}"):
        html = client.get(path).get_data(as_text=True)
        assert "Preferred day (not a confirmed appointment)" in html
        assert ">None<" not in html
        assert_saved_values(client.get(path), inquiry)


@pytest.mark.parametrize(("steps", "status", "controls", "handoff"), [
    ((), "Pending review", {"Accepted", "Declined"}, "decide whether the shop can take the job"),
    (("Accepted",), "Accepted", {"Completed"}, "mark this inquiry Completed"),
    (("Declined",), "Declined", set(), "shop will not take the job"),
    (("Accepted", "Completed"), "Completed", set(), "repair is finished"),
])
def test_queue_and_detail_agree_with_status_and_only_offer_legal_actions(app, steps, status, controls, handoff):
    inquiry = seed_inquiry(app)
    with app.app_context():
        for step in steps:
            update_status(inquiry["id"], step)
        saved = get_inquiry(inquiry["id"])
    client = signed_in_client(app)
    response = client.get(f"/inquiries/{inquiry['id']}")
    html = assert_saved_values(response, saved)
    assert saved["status"] == status
    assert "Next step" in html
    assert handoff in html
    assert "not a confirmed appointment or a guaranteed completion date" in html
    if status == "Accepted":
        assert "does not reserve a time or incur a charge" in html
    assert set(PageControls(html).status_values) == controls
    assert_saved_values(client.get("/inquiries"), saved)


@pytest.mark.parametrize("steps", [("Accepted", "Completed"), ("Declined",)])
def test_allowed_status_actions_redirect_and_are_saved(app, steps):
    inquiry = seed_inquiry(app)
    client = signed_in_client(app)
    detail_url = f"/inquiries/{inquiry['id']}"
    for status in steps:
        token = csrf_token(client.get(detail_url))
        response = client.post(f"{detail_url}/status", data={"status": status, "csrf_token": token})
        assert response.status_code == 303
        assert response.location == detail_url
        with app.app_context():
            expected = {**inquiry, "status": status}
            assert get_inquiry(inquiry["id"]) == expected
        assert_saved_values(client.get(detail_url), expected)
        assert_saved_values(client.get("/inquiries"), expected)


@pytest.mark.parametrize(("steps", "target"), [
    ((), "Completed"),
    ((), "Unknown"),
    ((), None),
    (("Accepted",), "Declined"),
    (("Accepted",), "Pending review"),
    (("Declined",), "Accepted"),
    (("Accepted", "Completed"), "Accepted"),
])
def test_forbidden_status_requests_show_current_detail_and_preserve_record(app, steps, target):
    inquiry = seed_inquiry(app)
    with app.app_context():
        for step in steps:
            update_status(inquiry["id"], step)
        before = get_inquiry(inquiry["id"])
    client = signed_in_client(app)
    detail_url = f"/inquiries/{inquiry['id']}"
    data = {"csrf_token": csrf_token(client.get(detail_url))}
    if target is not None:
        data["status"] = target
    response = client.post(f"{detail_url}/status", data=data)
    assert response.status_code == 409
    assert_saved_values(response, before)
    assert b'role="alert"' in response.data
    with app.app_context():
        assert get_inquiry(inquiry["id"]) == before


def test_stale_detail_cannot_overwrite_another_coordinators_decision(app):
    inquiry = seed_inquiry(app)
    client = signed_in_client(app)
    detail_url = f"/inquiries/{inquiry['id']}"
    token = csrf_token(client.get(detail_url))
    with app.app_context():
        current = update_status(inquiry["id"], "Accepted")
    response = client.post(f"{detail_url}/status", data={"status": "Declined", "csrf_token": token})
    assert response.status_code == 409
    assert_saved_values(response, current)
    assert set(PageControls(response.get_data(as_text=True)).status_values) == {"Completed"}
    with app.app_context():
        assert get_inquiry(inquiry["id"]) == current


def test_missing_inquiry_returns_404_for_read_and_valid_status_post(app):
    client = signed_in_client(app)
    assert client.get("/inquiries/99999").status_code == 404
    token = csrf_token(client.get("/inquiries"))
    response = client.post("/inquiries/99999/status", data={"status": "Accepted", "csrf_token": token})
    assert response.status_code == 404
    with app.app_context():
        assert list_inquiries() == []


def test_real_pages_and_status_action_require_coordinator_permission(app):
    inquiry = seed_inquiry(app)
    client = app.test_client()
    detail_url = f"/inquiries/{inquiry['id']}"
    for path in ("/inquiries", detail_url):
        response = client.get(path)
        assert response.status_code == 302
        assert response.location == "/login"
        assert inquiry["rider_label"].encode() not in response.data
        assert response.cache_control.no_store
    token = csrf_token(client.get("/login"))
    response = client.post(f"{detail_url}/status", data={"status": "Accepted", "csrf_token": token})
    assert response.status_code == 403
    with app.app_context():
        assert get_inquiry(inquiry["id"]) == inquiry


def test_real_status_action_requires_current_csrf_token(app):
    inquiry = seed_inquiry(app)
    client = signed_in_client(app)
    detail_url = f"/inquiries/{inquiry['id']}"
    csrf_token(client.get(detail_url))
    for token in (None, "forged-token"):
        data = {"status": "Accepted"}
        if token is not None:
            data["csrf_token"] = token
        assert client.post(f"{detail_url}/status", data=data).status_code == 400
    with app.app_context():
        assert get_inquiry(inquiry["id"]) == inquiry


def test_restart_preserves_queue_order_values_and_detail_status(app):
    first = seed_inquiry(app)
    second = seed_inquiry(app, rider_label="Synthetic Restart Rider B", preferred_day=None)
    with app.app_context():
        first = update_status(first["id"], "Accepted")
    original = signed_in_client(app)
    original_queue = original.get("/inquiries")
    assert_saved_values(original_queue, first)
    assert_saved_values(original_queue, second)

    restarted_app = create_app(dict(app.config))
    client = signed_in_client(restarted_app)
    for _ in range(2):
        response = client.get("/inquiries")
        assert response.status_code == 200
        html = assert_saved_values(response, first)
        assert_saved_values(response, second)
        links = PageControls(html).links
        assert links.index(f"/inquiries/{first['id']}") < links.index(f"/inquiries/{second['id']}")
        assert_saved_values(client.get(f"/inquiries/{first['id']}"), first)
        assert_saved_values(client.get(f"/inquiries/{second['id']}"), second)
    with restarted_app.app_context():
        assert list_inquiries() == [first, second]


def test_teammate_form_saves_and_redirects_to_registered_detail(app):
    client = signed_in_client(app)
    form = client.get("/inquiries/new")
    assert form.status_code == 200
    response = client.post("/inquiries", data={
        **VALID_INTAKE, "csrf_token": csrf_token(form),
    })
    assert response.status_code == 303
    with app.app_context():
        saved, = list_inquiries()
    assert response.location == f"/inquiries/{saved['id']}"
    assert saved == {**VALID_INTAKE, "id": saved["id"], "status": "Pending review", "needs_follow_up": False}
    assert_saved_values(client.get(response.location), saved)
    assert_saved_values(client.get("/inquiries"), saved)
    restarted = create_app(dict(app.config))
    restarted_client = signed_in_client(restarted)
    assert_saved_values(restarted_client.get(response.location), saved)
    assert_saved_values(restarted_client.get("/inquiries"), saved)


@pytest.mark.parametrize("invalid_fields", [{}, {**VALID_INTAKE, "problem_description": "   "}])
def test_teammate_form_rejects_invalid_intake_without_saving(app, invalid_fields):
    client = signed_in_client(app)
    token = csrf_token(client.get("/inquiries/new"))
    response = client.post("/inquiries", data={**invalid_fields, "csrf_token": token})
    assert response.status_code == 422
    with app.app_context():
        assert list_inquiries() == []


def test_teammate_intake_post_requires_authentication_and_csrf(app):
    client = app.test_client()
    assert client.get("/inquiries/new").location == "/login"
    assert client.post("/inquiries", data=VALID_INTAKE).status_code == 403
    client = signed_in_client(app)
    assert client.post("/inquiries", data=VALID_INTAKE).status_code == 400
    with app.app_context():
        assert list_inquiries() == []


def test_review3_request_lifecycle_and_handoff_survive_restart(app):
    """Follow one real HTTP intake through decisions and a new app instance."""
    client = signed_in_client(app)
    fields = {
        "rider_label": "Synthetic Integrated Rider",
        "bike_type": "city",
        "problem_description": "Rear brake squeaks when stopping.",
        "preferred_day": "Monday afternoon",
    }
    response = client.post("/inquiries", data={
        **fields, "csrf_token": csrf_token(client.get("/inquiries/new")),
    })
    assert response.status_code == 303
    detail_url = response.location
    with app.app_context():
        pending, = list_inquiries()
    assert pending == {**fields, "id": pending["id"], "status": "Pending review", "needs_follow_up": False}
    assert detail_url == f"/inquiries/{pending['id']}"

    def check_handoff(active_client, inquiry, next_step):
        queue = active_client.get("/inquiries")
        detail = active_client.get(detail_url)
        assert queue.status_code == detail.status_code == 200
        assert_saved_values(queue, inquiry)
        assert_follow_up_display(queue, inquiry["needs_follow_up"])
        html = assert_saved_values(detail, inquiry)
        assert_follow_up_display(detail, inquiry["needs_follow_up"])
        assert "Next step" in html
        assert next_step in html
        assert "Preferred day (not a confirmed appointment)" in html
        assert "not a confirmed appointment or a guaranteed completion date" in html
        return detail

    detail = check_handoff(client, pending, "decide whether the shop can take the job")
    flagged = client.post(f"{detail_url}/follow-up", data={
        "needs_follow_up": "true", "csrf_token": csrf_token(detail),
    })
    assert flagged.status_code == 303
    pending = {**pending, "needs_follow_up": True}
    with app.app_context():
        assert get_inquiry(pending["id"]) == pending
    detail = check_handoff(client, pending, "decide whether the shop can take the job")
    rejected = client.post(f"{detail_url}/status", data={
        "status": "Completed", "csrf_token": csrf_token(detail),
    })
    assert rejected.status_code == 409
    with app.app_context():
        assert get_inquiry(pending["id"]) == pending
    assert_saved_values(rejected, pending)

    for status, next_step in (
        ("Accepted", "mark this inquiry Completed"),
        ("Completed", "repair is finished"),
    ):
        response = client.post(f"{detail_url}/status", data={
            "status": status, "csrf_token": csrf_token(client.get(detail_url)),
        })
        assert response.status_code == 303
        assert response.location == detail_url
        current = {**pending, "status": status}
        with app.app_context():
            assert get_inquiry(pending["id"]) == current
        detail = check_handoff(client, current, next_step)

    assert PageControls(detail.get_data(as_text=True)).status_values == []
    assert PageControls(detail.get_data(as_text=True)).follow_up_values == []
    restarted = create_app(dict(app.config))
    restarted_client = signed_in_client(restarted)
    detail = check_handoff(restarted_client, current, "repair is finished")
    assert PageControls(detail.get_data(as_text=True)).status_values == []
    with restarted.app_context():
        assert list_inquiries() == [current]

    rejected = restarted_client.post(f"{detail_url}/status", data={
        "status": "Accepted", "csrf_token": csrf_token(detail),
    })
    assert rejected.status_code == 409
    with restarted.app_context():
        assert get_inquiry(pending["id"]) == current
    rejected_flag = restarted_client.post(f"{detail_url}/follow-up", data={
        "needs_follow_up": "false", "csrf_token": csrf_token(detail),
    })
    assert rejected_flag.status_code == 409
    with restarted.app_context():
        assert get_inquiry(pending["id"]) == current


def assert_follow_up_display(response, value):
    html = response.get_data(as_text=True)
    label = "Yes" if value else "No"
    assert re.search(r"<dt>\s*Needs follow-up\s*</dt>\s*<dd>\s*" + label + r"\s*</dd>", html)


def test_follow_up_default_set_clear_and_persistence(app):
    initial = seed_inquiry(app)
    assert initial["needs_follow_up"] is False
    client = signed_in_client(app)
    detail_url = f"/inquiries/{initial['id']}"
    for value in (True, False, True):
        detail = client.get(detail_url)
        controls = PageControls(detail.get_data(as_text=True))
        assert controls.follow_up_values == [str(value).lower()]
        response = client.post(f"{detail_url}/follow-up", data={
            "needs_follow_up": str(value).lower(), "csrf_token": csrf_token(detail),
        })
        assert response.status_code == 303
        assert response.location == detail_url
        with app.app_context():
            assert get_inquiry(initial["id"]) == {**initial, "needs_follow_up": value}
        for path in ("/inquiries", detail_url):
            assert_follow_up_display(client.get(path), value)
    restarted = create_app(dict(app.config))
    client = signed_in_client(restarted)
    for path in ("/inquiries", detail_url):
        assert_follow_up_display(client.get(path), True)
    with restarted.app_context():
        assert list_inquiries() == [{**initial, "needs_follow_up": True}]


@pytest.mark.parametrize("value", [False, True])
@pytest.mark.parametrize("steps", [("Accepted",), ("Accepted", "Completed"), ("Declined",)])
def test_follow_up_remains_visible_but_read_only_after_pending(app, value, steps):
    inquiry = seed_inquiry(app)
    with app.app_context():
        set_follow_up(inquiry["id"], value)
        for step in steps:
            update_status(inquiry["id"], step)
        before = get_inquiry(inquiry["id"])
    client = signed_in_client(app)
    detail_url = f"/inquiries/{inquiry['id']}"
    detail = client.get(detail_url)
    assert PageControls(detail.get_data(as_text=True)).follow_up_values == []
    assert b"read-only" in detail.data
    for path in ("/inquiries", detail_url):
        assert_follow_up_display(client.get(path), value)
    for attempted in ("true", "false"):
        response = client.post(f"{detail_url}/follow-up", data={
            "needs_follow_up": attempted, "csrf_token": csrf_token(detail),
        })
        assert response.status_code == 409
        assert_follow_up_display(response, value)
        with app.app_context():
            assert get_inquiry(inquiry["id"]) == before


@pytest.mark.parametrize("value", [None, "yes", "1", "0", "", "unknown"])
def test_follow_up_rejects_missing_or_invalid_values(app, value):
    inquiry = seed_inquiry(app)
    client = signed_in_client(app)
    detail_url = f"/inquiries/{inquiry['id']}"
    data = {"csrf_token": csrf_token(client.get(detail_url))}
    if value is not None:
        data["needs_follow_up"] = value
    assert client.post(f"{detail_url}/follow-up", data=data).status_code == 422
    with app.app_context():
        assert get_inquiry(inquiry["id"]) == inquiry


def test_follow_up_permissions_csrf_missing_id_and_stale_page(app):
    inquiry = seed_inquiry(app)
    detail_url = f"/inquiries/{inquiry['id']}"
    assert app.test_client().post(f"{detail_url}/follow-up", data={"needs_follow_up": "true"}).status_code == 403
    client = signed_in_client(app)
    token = csrf_token(client.get(detail_url))
    for invalid_token in (None, "forged"):
        data = {"needs_follow_up": "true"}
        if invalid_token is not None:
            data["csrf_token"] = invalid_token
        assert client.post(f"{detail_url}/follow-up", data=data).status_code == 400
    with app.app_context():
        assert get_inquiry(inquiry["id"]) == inquiry
        current = update_status(inquiry["id"], "Accepted")
    assert client.post(f"{detail_url}/follow-up", data={"needs_follow_up": "true", "csrf_token": token}).status_code == 409
    assert client.post("/inquiries/99999/follow-up", data={"needs_follow_up": "true", "csrf_token": token}).status_code == 404
    with app.app_context():
        assert get_inquiry(inquiry["id"]) == current


def test_follow_up_migrates_existing_store_without_losing_records(app, tmp_path):
    database = tmp_path / "legacy.sqlite"
    legacy = {**VALID_INTAKE, "id": 7, "status": "Accepted"}
    with sqlite3.connect(database) as db:
        db.executescript("""
            CREATE TABLE inquiries (
                id INTEGER PRIMARY KEY AUTOINCREMENT, rider_label TEXT NOT NULL,
                bike_type TEXT NOT NULL, problem_description TEXT NOT NULL,
                preferred_day TEXT, status TEXT NOT NULL DEFAULT 'Pending review'
            );
            CREATE TABLE coordinator_login_limit (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                expires_at INTEGER NOT NULL, attempts INTEGER NOT NULL
            );
            INSERT INTO coordinator_login_limit VALUES (1, 9999999999, 3);
        """)
        db.execute(
            "INSERT INTO inquiries (rider_label,bike_type,problem_description,preferred_day,id,status) VALUES (?,?,?,?,?,?)",
            tuple(legacy.values()),
        )
    config = {**dict(app.config), "DATABASE": database}
    migrated = create_app(config)
    with migrated.app_context():
        assert list_inquiries() == [{**legacy, "needs_follow_up": False}]
        new = create_inquiry(**VALID_INTAKE)
        assert new["id"] > legacy["id"]
        assert new["needs_follow_up"] is False
        flagged = set_follow_up(new["id"], True)
    restarted = create_app(config)
    with restarted.app_context():
        assert list_inquiries() == [{**legacy, "needs_follow_up": False}, flagged]
    with sqlite3.connect(database) as db:
        assert db.execute("SELECT attempts FROM coordinator_login_limit WHERE id=1").fetchone() == (3,)
        assert [column[1] for column in db.execute("PRAGMA table_info(inquiries)")].count("needs_follow_up") == 1
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("UPDATE inquiries SET needs_follow_up=3 WHERE id=7")
