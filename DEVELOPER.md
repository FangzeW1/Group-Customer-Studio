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
| `needs_follow_up` | INTEGER NOT NULL, constrained to 0 or 1 | Defaults to false; returned as a Python boolean. Separate from status. |

Startup installs validation triggers on new and existing databases. They
check all three text fields on inserts and updates that name any of those
fields. Existing rows are preserved, and status-only updates can still change
legacy rows with invalid text. The triggers use Python's whitespace set for
the nonblank checks and measure the original text, including spaces.
SQLite checks the stored value after applying TEXT affinity, which can
convert a numeric SQL value to text. Descriptions and preferred-day values
containing NUL are rejected because SQLite's text length stops at the first
NUL.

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
| `set_follow_up(inquiry_id, needs_follow_up)` | Integer inquiry ID and a Python boolean. | Returns the saved record. Missing ID raises `InquiryNotFoundError`; non-pending raises `FollowUpNotAllowedError`; a non-boolean raises `InquiryValidationError`. Rejected writes leave the record unchanged. |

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
| `GET /login`, `POST /login` | Public coordinator login. POST requires a CSRF token and redirects to the landing page on success. |
| `POST /logout` | Clears the browser session and redirects to the landing page. Requires a CSRF token. |
| `GET /healthz` | Public HTTP liveness check returning only `{"status": "ok"}`. |
| `GET /` | Implemented landing page. Templates can extend `base.html` and override the `title` and `content` blocks. |
| `GET /inquiries/new` | Teammate's staff intake form (`inquiries.new`), integrated from PR #5. Uses `PREFERRED_DAY_LABEL`. |
| `POST /inquiries` | Teammate's intake action (`inquiries.create`). Uses `create_inquiry`, renders field errors with HTTP 422, or redirects with HTTP 303 to `inquiries.detail`. |
| `GET /inquiries` | Implemented queue (`inquiries.queue`). Uses `list_inquiries` to display records in creation order. |
| `GET /inquiries/<int:inquiry_id>` | Implemented detail (`inquiries.detail`). Uses `get_inquiry`, returns 404 for a missing ID and shows the saved status with its next step from the spec. |
| `POST /inquiries/<int:inquiry_id>/status` | Implemented status action (`inquiries.change_status`). Uses `update_status`; returns 404 for a missing ID or 409 with current details for a rejected transition. Redirects with HTTP 303 to detail on success. |
| `POST /inquiries/<int:inquiry_id>/follow-up` | `inquiries.change_follow_up`; submit `needs_follow_up=true` or `false` with CSRF. Returns 303 on success, 404 missing ID, 422 invalid flag, or 409 outside Pending review. |

Startup adds the flag column to pre-change SQLite databases under a write
transaction. Existing records default false and are preserved; repeated startup
does not re-add the column. Status changes preserve the flag. Back up deployed
SQLite storage before upgrades using the existing README instructions.

## Coordinator access and forms

Place coordinator inquiry routes at `/inquiries` or below `/inquiries/`.
An application-level check protects every method on those paths, including
routes added by future blueprints. Signed-out GET and HEAD requests redirect to
login. Other signed-out requests receive HTTP 403 before any handler runs.
Keep GET and HEAD read-only.

Every HTML form that writes state, including intake and status updates, needs
this hidden input. The shared template already includes it for logout.

```html
<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
```

Send the token in the form body. Missing, stale, and mismatched tokens return
HTTP 400 before the view runs. Login replaces the pre-login session, so obtain
a fresh token from a rendered page after logging in. The service functions
remain available for direct calls in application-context tests.

## Testing coordinator routes

Pass `TESTING=True`, a temporary `DATABASE` path, a test-only `SECRET_KEY`
of at least 32 characters, `COORDINATOR_USERNAME`, and
`COORDINATOR_PASSWORD_HASH` from Werkzeug's `generate_password_hash` with
`method="scrypt"` to `create_app`. Tests ignore shell credentials and default
to development cookie settings. Pass `AUTH_ENV="production"` and use an
HTTPS test base URL to exercise secure cookies. Use the same test client to
GET `/login`, POST the login token and credentials, then fetch a fresh token
from the landing page or the protected form. A separate client can verify
that direct unauthorized requests cannot reach the handler.

Sessions expire after eight hours and logout clears the browser cookie.
The cookie is signed and has no server-side revocation record. A copied cookie
can remain valid until expiry or rotation of the credentials or signing key.
The single coordinator account shares a SQLite-backed login limit across
clients. Tests that exercise login throttling should use an isolated database
and can patch the clock in `bench_bolt.login_limit`. See [README.md](README.md)
for deployment settings and rate-limit behavior.

## Container verification and publishing

To reproduce the CI smoke test locally with Docker running and the project
dependencies installed:

```sh
python -m pytest
docker build -t bench-bolt:local .
python .github/scripts/smoke-image.py bench-bolt:local
```

The smoke script starts the built image in production mode with randomly
generated synthetic credentials, a fresh named SQLite volume, and a port
bound only to runner loopback. It checks the runtime UID, liveness response,
login and session cookie, and rejection of direct unauthorized inquiry
requests. A successful login leaves a SQLite login-attempt row that the test
reads again after recreating the container with the original volume. The
script removes its test container and volume. It passes credentials only as
runtime environment variables. The build context excludes the smoke script
and secret files.

On `main` pushes, the workflow saves the tested image as a short-lived artifact
and loads it into the publish job. That job alone has package-write permission.
The preview and full SHA tags come from the same tested image.
See [README.md](README.md) for public package setup, deployment verification,
and rollback using `BENCH_BOLT_IMAGE`. The image smoke test exercises the
application-level guard on inquiry paths. Workflow acceptance checks for the
teammate pages remain separate.
