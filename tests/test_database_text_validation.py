import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from bench_bolt import create_app


INSERT_INQUIRY = """
    INSERT INTO inquiries (rider_label, bike_type, problem_description, preferred_day)
    VALUES (:rider_label, 'city', :problem_description, :preferred_day)
"""
VALID_TEXT = {
    "rider_label": " Synthetic rider ",
    "problem_description": "\u00e9" * 240,
    "preferred_day": "\U0001f6b2" * 40,
}


@pytest.fixture
def connection(tmp_path):
    config = {"TESTING": True, "DATABASE": tmp_path / "test.sqlite"}
    create_app(config)
    with closing(sqlite3.connect(config["DATABASE"])) as db:
        yield db


@pytest.mark.parametrize(("field", "value"), [
    ("rider_label", ""),
    ("rider_label", " \t\r\n\v\f"),
    ("rider_label", "\x1c\x85\u00a0\u2003\u2028\u3000"),
    ("problem_description", ""),
    ("problem_description", " \t\r\n\v\f"),
    ("problem_description", "\x1f\u1680\u2029\u202f\u205f"),
    ("problem_description", "\u00e9" * 241),
    ("problem_description", "X\0" + "\u00e9" * 239),
    ("preferred_day", "\U0001f6b2" * 41),
    ("preferred_day", "X\0" + "\U0001f6b2" * 39),
])
def test_direct_writes_reject_invalid_text(connection, field, value):
    with pytest.raises(sqlite3.IntegrityError, match=field):
        connection.execute(INSERT_INQUIRY, {**VALID_TEXT, field: value})
    assert connection.execute("SELECT count(*) FROM inquiries").fetchone() == (0,)

    saved = connection.execute(INSERT_INQUIRY, VALID_TEXT)
    with pytest.raises(sqlite3.IntegrityError, match=field):
        connection.execute(
            f"UPDATE inquiries SET {field} = ? WHERE id = ?", (value, saved.lastrowid)
        )
    assert connection.execute(f"SELECT {field} FROM inquiries").fetchone() == (
        VALID_TEXT[field],
    )


@pytest.mark.parametrize("preferred_day", [None, "", VALID_TEXT["preferred_day"]])
def test_valid_direct_writes(connection, preferred_day):
    fields = {**VALID_TEXT, "preferred_day": preferred_day}
    saved = connection.execute(INSERT_INQUIRY, fields)
    updated_day = VALID_TEXT["preferred_day"] if preferred_day is None else None
    updated_label = "\t\u2003Rider\u00a0 "
    updated_description = " " + "\U0001f6b2" * 239
    connection.execute(
        """UPDATE inquiries
           SET rider_label = ?, problem_description = ?, preferred_day = ?
           WHERE id = ?""",
        (updated_label, updated_description, updated_day, saved.lastrowid),
    )
    assert connection.execute(
        "SELECT rider_label, problem_description, preferred_day FROM inquiries"
    ).fetchone() == (updated_label, updated_description, updated_day)


def test_startup_adds_validation_to_existing_database(tmp_path):
    config = {"TESTING": True, "DATABASE": tmp_path / "legacy.sqlite"}
    schema = Path(__file__).resolve().parents[1] / "bench_bolt" / "schema.sql"
    legacy_schema = schema.read_text(encoding="utf-8").split("CREATE TRIGGER", 1)[0]
    legacy_row = (7, "\t", "city", "\u00e9" * 241, None, "Accepted")
    login_limit = (1, 2_000_000_000, 3)

    with closing(sqlite3.connect(config["DATABASE"])) as db:
        with db:
            db.executescript(legacy_schema)
            db.execute(
                """INSERT INTO inquiries
                   (id, rider_label, bike_type, problem_description, preferred_day, status)
                   VALUES (?, ?, ?, ?, ?, ?)""", legacy_row
            )
            db.execute("INSERT INTO coordinator_login_limit VALUES (?, ?, ?)", login_limit)

        for _ in range(2):
            create_app(config)
            assert db.execute(
                """SELECT id, rider_label, bike_type, problem_description,
                          preferred_day, status FROM inquiries"""
            ).fetchall() == [legacy_row]
            assert db.execute("SELECT * FROM coordinator_login_limit").fetchall() == [
                login_limit,
            ]
            with pytest.raises(sqlite3.IntegrityError, match="rider_label"):
                db.execute(INSERT_INQUIRY, {**VALID_TEXT, "rider_label": ""})
            with pytest.raises(sqlite3.IntegrityError, match="problem_description"):
                db.execute("UPDATE inquiries SET rider_label = 'Rider' WHERE id = 7")
            db.rollback()

        with db:
            db.execute("UPDATE inquiries SET status = 'Completed' WHERE id = 7")
            assert db.execute(INSERT_INQUIRY, VALID_TEXT).lastrowid == 8
        assert db.execute("SELECT status FROM inquiries WHERE id = 7").fetchone() == (
            "Completed",
        )
