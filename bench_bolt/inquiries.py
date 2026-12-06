from .db import get_db

BIKE_TYPES = ("city", "road", "other")
PENDING_REVIEW = "Pending review"
ACCEPTED = "Accepted"
DECLINED = "Declined"
COMPLETED = "Completed"

ALLOWED_TRANSITIONS = {
    PENDING_REVIEW: (ACCEPTED, DECLINED),
    ACCEPTED: (COMPLETED,),
    DECLINED: (),
    COMPLETED: (),
}

PREFERRED_DAY_LABEL = "Preferred day (not a confirmed appointment)"


class InquiryValidationError(ValueError):
    def __init__(self, errors):
        self.errors = errors
        super().__init__("Invalid inquiry fields")


class InquiryNotFoundError(LookupError):
    pass


class InvalidTransitionError(ValueError):
    pass


def create_inquiry(
    *, rider_label=None, bike_type=None, problem_description=None, preferred_day=None
):
    errors = {}
    if not isinstance(rider_label, str) or not rider_label.strip():
        errors["rider_label"] = "Enter a synthetic rider label."
    if not isinstance(bike_type, str) or bike_type not in BIKE_TYPES:
        errors["bike_type"] = "Choose city, road or other."
    if (not isinstance(problem_description, str)
            or not problem_description.strip()
            or len(problem_description) > 240):
        errors["problem_description"] = "Enter a nonblank description of up to 240 characters."
    if preferred_day is not None and (
        not isinstance(preferred_day, str) or len(preferred_day) > 40
    ):
        errors["preferred_day"] = "Enter preferred-day text of up to 40 characters."
    if errors:
        raise InquiryValidationError(errors)

    db = get_db()
    with db:
        cursor = db.execute(
            """INSERT INTO inquiries
               (rider_label, bike_type, problem_description, preferred_day)
               VALUES (?, ?, ?, ?)""",
            (rider_label, bike_type, problem_description, preferred_day),
        )
        return get_inquiry(cursor.lastrowid)


def get_inquiry(inquiry_id):
    row = get_db().execute(
        "SELECT * FROM inquiries WHERE id = ?", (inquiry_id,)
    ).fetchone()
    return dict(row) if row is not None else None


def list_inquiries():
    rows = get_db().execute("SELECT * FROM inquiries ORDER BY id")
    return [dict(row) for row in rows]


def update_status(inquiry_id, new_status):
    db = get_db()
    with db:
        # Hold the write lock from the status read through the update.
        db.execute("BEGIN IMMEDIATE")
        inquiry = get_inquiry(inquiry_id)
        if inquiry is None:
            raise InquiryNotFoundError(f"Inquiry {inquiry_id} was not found.")
        current_status = inquiry["status"]
        if not isinstance(new_status, str) or new_status not in ALLOWED_TRANSITIONS[current_status]:
            raise InvalidTransitionError(f"Cannot change {current_status} to {new_status}.")
        db.execute("UPDATE inquiries SET status = ? WHERE id = ?", (new_status, inquiry_id))
        inquiry["status"] = new_status
        return inquiry
