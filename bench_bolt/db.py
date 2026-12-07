import sqlite3

from flask import current_app, g


def get_db():
    if "db" not in g:
        connection = sqlite3.connect(current_app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        g.db = connection
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        with app.open_resource("schema.sql", mode="r") as schema:
            get_db().executescript(schema.read())
        # CREATE TABLE IF NOT EXISTS also needs an additive migration for stores
        # created before the follow-up flag existed. Serialize check and ALTER.
        db = get_db()
        with db:
            db.execute("BEGIN IMMEDIATE")
            columns = {row["name"] for row in db.execute("PRAGMA table_info(inquiries)")}
            if "needs_follow_up" not in columns:
                db.execute(
                    "ALTER TABLE inquiries ADD COLUMN needs_follow_up "
                    "INTEGER NOT NULL DEFAULT 0 CHECK (needs_follow_up IN (0, 1))"
                )
