from time import time

from .db import get_db

ATTEMPT_LIMIT = 10
WINDOW_SECONDS = 300


def reserve_login_attempt():
    """Return zero when permitted, otherwise seconds until another attempt."""
    db = get_db()
    with db:
        db.execute("BEGIN IMMEDIATE")
        now = int(time())
        bucket = db.execute(
            "SELECT expires_at, attempts FROM coordinator_login_limit WHERE id = 1"
        ).fetchone()

        if bucket is None or bucket["expires_at"] <= now:
            db.execute(
                "INSERT OR REPLACE INTO coordinator_login_limit VALUES (1, ?, 1)",
                (now + WINDOW_SECONDS,),
            )
        elif bucket["attempts"] >= ATTEMPT_LIMIT:
            return bucket["expires_at"] - now
        else:
            db.execute("UPDATE coordinator_login_limit SET attempts = attempts + 1 WHERE id = 1")

    return 0
