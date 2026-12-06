# Bench & Bolt developer integration guide

The foundation follows the proposed staff-intake option in [SPEC.md](SPEC.md).
Team approval is pending.

## Database

The application factory creates the SQLite schema if needed and preserves
existing data. Each Flask application context gets one connection, closed at
teardown. Use the inquiry functions for reads and writes. They bind user
values as SQL parameters. Each write commits on success and rolls back on
failure. Status updates hold a write transaction across the status read and
update so competing requests check the latest committed status.

The `inquiries` table and returned dictionaries have the same fields.

| Column | SQLite type | Meaning |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Generated unique ID. Ascending ID also gives creation order. |
| `rider_label` | TEXT NOT NULL | Nonblank synthetic label with no prescribed format or length limit. |
| `bike_type` | TEXT NOT NULL | `city`, `road` or `other`. |
| `problem_description` | TEXT NOT NULL | Nonblank text of 1–240 characters. |
| `preferred_day` | TEXT, nullable | Optional text of up to 40 characters. Omitted values are `NULL`, returned as `None`. |
| `status` | TEXT NOT NULL | `Pending review`, `Accepted`, `Declined` or `Completed`. Defaults to `Pending review`. |

## Shared Python functions

Import `create_app` from `bench_bolt`. Call `create_app(test_config=None)`
with an optional configuration mapping. It returns a Flask app with an
initialized database. Set `DATABASE` to a temporary filesystem path for
isolated tests. Reuse that path to test restarts. The default file is
`instance/bench_bolt.sqlite`.

Import the following functions and exceptions from `bench_bolt.inquiries`.
Call them from a Flask request or inside `with app.app_context():`.

| Function | Arguments | Return and errors |
| --- | --- | --- |
| `create_inquiry(...)` | Keyword-only `rider_label`, `bike_type`, `problem_description` and optional `preferred_day`. Missing fields default to `None`. | Returns the new record dictionary. Raises `InquiryValidationError` with an `.errors` dictionary keyed by invalid field name. Invalid input creates no record. |
| `get_inquiry(inquiry_id)` | Integer inquiry ID. | Returns a record dictionary or `None` if the ID is absent. |
| `list_inquiries()` | None. | Returns a list of record dictionaries, oldest first. An empty store returns an empty list. |
| `update_status(inquiry_id, new_status)` | Integer inquiry ID and exact status string. | Returns the updated record dictionary. Raises `InquiryNotFoundError` for a missing ID or `InvalidTransitionError` for a forbidden or unknown status. Rejected changes leave the record unchanged. |

These functions preserve submitted text, including leading and trailing spaces.
Required free-text fields must contain a non-whitespace character. Synthetic
labels are a fixture convention. SQLite errors propagate to the caller.
Low-level `bench_bolt.db.get_db()` returns the current context's
`sqlite3.Connection` with `sqlite3.Row` results. `init_app(app)` initializes
the schema and registers teardown, and `close_db(_error=None)` closes the
context connection. Both lifecycle functions return `None`.

Use `BIKE_TYPES` for form choices and `ALLOWED_TRANSITIONS` for display
controls. Send the exact status string on updates so the service can enforce
the same rules for direct requests. Pending review allows Accepted or Declined.
Accepted allows Completed. Declined and Completed allow no changes, and
same-status updates are rejected.

## Flask routes

| Method and path | Intended behavior |
| --- | --- |
| `GET /` | Implemented landing page. Templates can extend `base.html` and override the `title` and `content` blocks. |
| `GET /inquiries/new` | Proposed staff intake form. Use `PREFERRED_DAY_LABEL` for the optional field. |
| `POST /inquiries` | Proposed intake action. Pass the four intake fields to `create_inquiry`. Render field errors with HTTP 422 or redirect with HTTP 303 to the new detail page. |
| `GET /inquiries` | Proposed queue. Call `list_inquiries` to display records in creation order. |
| `GET /inquiries/<int:inquiry_id>` | Proposed detail and intake confirmation. Call `get_inquiry`, return 404 for a missing ID and show the saved status with its next step from the spec. |
| `POST /inquiries/<int:inquiry_id>/status` | Proposed status action. Pass the ID and submitted `status` to `update_status`. Return 404 for a missing ID or 409 for a rejected transition. Redirect with HTTP 303 to detail on success. |

Keep the prototype on loopback. Before public deployment, enforce coordinator
permissions on the server for private queue and staff-only detail reads and for
coordinator writes, including intake and status changes. Direct unauthorized
requests must expose no private data and cause no mutations. Authentication and
production deployment are assigned to a later phase.
