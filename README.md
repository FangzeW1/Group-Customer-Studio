# Group-Customer-Studio

Bench & Bolt is a fictional repair-inquiry queue for IS218. See [SPEC.md](SPEC.md)
for the proposed workflow and [the integration guide](DEVELOPER.md) for the shared
functions and route proposals.

## Current Project Status

- PRs #5 and #6 were integrated and merged through [PR #10](https://github.com/FangzeW1/Group-Customer-Studio/pull/10).
- All 123 automated tests passed after integration.
- The production image workflow successfully tested, built, and published the integrated image. [Workflow run 47753220781](https://github.com/FangzeW1/Group-Customer-Studio/actions/runs/47753220781)
- The integrated application was deployed on December 7, 2026. [Live application](https://bench-bolt.fwang-is373.lol/)
- Production container health, HTTPS, SQLite integrity, and the Needs follow-up migration were verified.
- The production database and deployment configuration were backed up before the upgrade.
- Independent teammate testing and final acceptance evidence are still being collected.

## Team Contributions

### FangzeW1 / Invisible — Foundation, Security, Integration, and Deployment

- Established the Flask application foundation, shared service functions, and SQLite database.
- Implemented coordinator authentication, session security, CSRF protection, and persistent login throttling.
- Prepared the initial customer discovery notes and application specification.
- Configured Docker, Gunicorn, Traefik HTTPS routing, and GitHub Actions image verification and publication.
- Implemented database-level validation improvements in response to peer review. [Issue #7](https://github.com/FangzeW1/Group-Customer-Studio/issues/7)
- Reviewed and manually retested the usability improvements. [Issue #8](https://github.com/FangzeW1/Group-Customer-Studio/issues/8)
- Integrated teammates' branches, resolved a navigation conflict, and manually verified the complete inquiry lifecycle.
- Created and merged [PR #10](https://github.com/FangzeW1/Group-Customer-Studio/pull/10) after all 123 automated tests passed.
- Backed up the production database and configuration, deployed the verified image, and checked container health, HTTPS, and database migration.

### Joseph — Inquiry Intake

- Built the repair inquiry intake form in [PR #5](https://github.com/FangzeW1/Group-Customer-Studio/pull/5), including the HTML/Jinja template, CSS styling, and homepage navigation link.
- Addressed teammate feedback in [Issue #8](https://github.com/FangzeW1/Group-Customer-Studio/issues/8) by adding clearer required/optional indicators and a live character counter.
- Implemented required and optional field indicators, form error messages, preservation of entered values after invalid submissions, and a live 240-character counter for the problem description.
- Connected the form to the existing inquiry service functions and configured successful submissions to redirect to the saved inquiry detail page.
- Manually tested the integrated application preview by submitting multiple fictional inquiries, checking that saved information appeared correctly in the queue and detail pages, and testing Accepted, Declined, and Completed status changes.
- Verified required-field and character-limit behavior, persistence after logging out and back in, restricted access while logged out, and the absence of further actions for terminal statuses.
- Reviewed the database implementation and opened [Issue #7](https://github.com/FangzeW1/Group-Customer-Studio/issues/7), recommending database-level validation for rider labels, problem descriptions, and preferred-day values.
- Independently tested the teammate's database validation improvements after they were implemented. Ran `python -m pytest` and confirmed **80 tests passed**.

### JoshMathai — Coordinator Workflow

### Ximena — Independent Testing and Verification


## First Working Slice

Part 3 provides the coordinator inquiry queue, saved detail pages, permitted
status actions, and status-specific next steps. See the [Part 3 handoff](PART3.md)
for a local preview, integration instructions, a design-pattern explanation,
and a real classmate task.

- Repository: [Group-Customer-Studio](https://github.com/FangzeW1/Group-Customer-Studio).
- Relevant checks: [coordinator route tests](tests/test_coordinator.py);
  run `python -m pytest` after installing dependencies.
- The integrated application includes the teammate's Part 2 form from PR #5. Its
  `inquiries.detail` redirect opens Part 3's saved detail page.
- Still required for the shared checkpoint: perform a human trial of valid/invalid submissions and restart, record teammate ownership
  and cross-review, and record an actual classmate trial. The repository's
  fictional customer input is simulated. See [PART3.md](PART3.md).

Once the team completes that evidence, use the direct link to this
**First Working Slice** heading as the shared submission link.

First Working Slice verification: **109 tests passed locally** with Python 3.11.5. A valid
synthetic HTTP submission redirects to its saved detail, appears in the queue,
and remains after a fresh app instance uses the same SQLite file. Invalid
submissions return 422 without saving. Coordinator permissions, CSRF, allowed
and rejected status changes, exact saved values, and creation order are checked.

The small design pattern is a service layer: HTTP views call the shared inquiry
functions for storage and status rules. Queue and detail reuse a saved-fields
template macro so their displayed values and labels agree.

| Contribution | Owner from team discussion | Human cross-review |
| --- | --- | --- |
| Foundation, authentication, deployment | Invisible | Pending team record |
| Intake form (PR #5) | grape | Pending team record |
| Queue, detail, status interface, integration checks | JoshMathai with AI assistance | Pending team record |
| Workflow verification and final test evidence | Ximena proposed; team confirmation pending | Pending team record |

Real classmate trial: **completed**. A real classmate tested the
application and submitted feedback through
[GitHub Issue #8](https://github.com/FangzeW1/Group-Customer-Studio/issues/8).
The review identified improvements to the inquiry form's required and
optional field indicators and its live character counter. The feedback
was addressed, and the reviewer confirmed the improvements.

Simulated customer input is labeled in
[the discovery notes](customer-kit/CUSTOMER-NOTES.md).


## Integrated Build

Review 3 contribution: **JoshMathai with AI assistance**. This section follows
one synthetic city-bike inquiry through the integrated Part 2 form and Part 3
queue, detail, status, and handoff views.

- Repository: [Group-Customer-Studio](https://github.com/FangzeW1/Group-Customer-Studio).
- Change and integration record: [PR #6](https://github.com/FangzeW1/Group-Customer-Studio/pull/6),
  including the teammate's existing form from PR #5.
- Relevant test: [test_review3_request_lifecycle_and_handoff_survive_restart](tests/test_coordinator.py).

**Verified result, December 6, 2026:** code revision `9d217ea` passed **109
tests locally** and **109 tests on GitHub Actions**. The same GitHub run also
passed the production image build and smoke test. [Verification run](https://github.com/FangzeW1/Group-Customer-Studio/actions/runs/47731998552).
Every workflow step in the table below is asserted by the lifecycle test; the
additional flag/migration checks passed in the same suite. These results do
not stand in for a real peer trial or teammate cross-review.

### One request through the agreed workflow

Reproduce the integrated check from the repository root after installing the
dependencies in [Run locally](#run-locally):

```sh
python -m pytest tests/test_coordinator.py::test_review3_request_lifecycle_and_handoff_survive_restart -q
python -m pytest -q
```

The test submits **Synthetic Integrated Rider**, a `city` bike, the problem
“Rear brake squeaks when stopping.” and preferred day “Monday afternoon.” It
uses an authenticated Flask HTTP test client, real temporary SQLite storage,
and the actual form/status routes. No customer contact information is used.

| Step | Checked behavior |
| --- | --- |
| Store | Valid form POST returns 303 to the generated inquiry ID; all fields are saved with Pending review. |
| Queue and detail | Both display the same ID, exact saved fields, and Pending review status. |
| Follow-up change | Needs follow-up defaults to No; a pending inquiry can be marked Yes. Queue and detail agree. |
| Rejected action | A direct attempt to change Pending review to Completed returns 409; every saved field and status remains unchanged. |
| Accept | Pending review becomes Accepted; queue and detail agree and explain the next step without reserving a time or charging anything. |
| Complete and hand off | Accepted becomes Completed; detail says staff recorded that the repair is finished. The inquiry is closed and has no status buttons. |
| Restart | A fresh application instance using the same SQLite file preserves the ID, exact fields, queue order, Completed status, and saved follow-up flag; queue/detail still agree. |
| Terminal protection | Trying to accept the Completed inquiry returns 409 and preserves the saved record. |
| Follow-up protection | Clearing the saved flag after completion returns 409 and preserves the record. The flag remains visible without an edit button. |

The detail page is the handoff artifact: it shows saved status and its next
step for the coordinator to communicate. It does not send an external message,
confirm an appointment, promise a completion date, or collect payment. Restart
evidence here is a new application instance against the same store; a human
stop/start trial of the deployed server remains separate.

### Simulated customer's one change

The [fictional Bench & Bolt scenario](customer-kit/scenarios/repair-shop.md)
defines one change: **Needs follow-up**, a boolean flag separate from status.
If agreed, it defaults false, can be set/cleared only while Pending review,
remains visible but read-only afterward, survives restart, and agrees in the
queue and detail.

**Decision: implement.** JoshMathai reported that the team agreed to implement
the change. This is recorded in the [shared customer notes](customer-kit/CUSTOMER-NOTES.md#change-request-needs-follow-up),
separately from any simulated-customer acceptance or real peer observations.
The finishing-week date is still unconfirmed in those notes.

Impact and implementation: one stored boolean, an additive migration for
existing SQLite files, a service operation and authenticated/CSRF-protected
`POST /inquiries/<id>/follow-up`, and shared queue/detail display. The default
is false. Only Pending review permits changing it; later statuses retain the
flag read-only. Existing status transitions and intake fields are unchanged,
and the feature sends no automatic messages. Invalid flag input returns 422,
a forbidden flag change returns 409, and neither changes the stored record.
Migration is automatic at app startup and preserves existing fields, IDs,
statuses, creation order, and the login-attempt table. Follow the existing
database backup instructions before a deployment upgrade.

Additional tests exercise default/set/clear, persistence, both flag values in
Accepted/Declined/Completed, stale pages, permissions, CSRF, invalid input,
missing IDs, legacy-store migration, repeated startup, and the database boolean
constraint. See the follow-up tests in [test_coordinator.py](tests/test_coordinator.py).

### Real peer observations and teammate check

These are human checks and remain **pending**. Automated checks and simulated
Maya feedback are recorded separately and do not fill these fields.

| Evidence to record | Current state |
| --- | --- |
| Real peer name and observation date | Pending |
| Task | Create a fictional city-bike inquiry, find it by ID, explain the preferred-day limit, accept/complete it, compare the handoff with the queue, and check it after restart. |
| What the peer actually observed | Pending |
| Resulting change or reason for no change, plus retest | Pending |
| Teammate checker, revision checked, and actual result | Pending |
| Team decision on the follow-up flag | Implement, reported by JoshMathai; implemented in this branch. |
| Separate simulated-customer acceptance of the implementation | Pending; no acceptance is fabricated. |

Each teammate submits this section's same direct link with their own accurate
contribution line. For this contribution: “I integrated the coordinator queue,
detail, and status handoff with the intake form and added an automated request
lifecycle, rejected-action, and restart check, with AI assistance.”

## Improve and Hand Off

Review 4 contribution: **JoshMathai with AI assistance**.

- App: [Bench & Bolt team preview](https://bench-bolt.fwang-is373.lol/).
  The integration and follow-up change in this branch need merge/redeployment;
  another person can run the current code locally using the handoff below.
- Repository: [Group-Customer-Studio](https://github.com/FangzeW1/Group-Customer-Studio).
- Change/fix record: [PR #6](https://github.com/FangzeW1/Group-Customer-Studio/pull/6),
  integrating the form from PR #5 with the queue/detail/status workflow.
- Setup and one real peer task: [HANDOFF.md](HANDOFF.md).
- Relevant tests: [coordinator and follow-up checks](tests/test_coordinator.py).
- Verified code `9d217ea`: **109 tests passed locally and on GitHub**, plus
  production image build/smoke verification. [Actual verification run](https://github.com/FangzeW1/Group-Customer-Studio/actions/runs/47731998552).

### Working task and handoff

Another person can clone this branch, install requirements in a virtual
environment, and run the local preview with generated credentials and persistent
synthetic SQLite data. [HANDOFF.md](HANDOFF.md) includes macOS/Linux/Windows
commands, the expected customer task, restart instructions, and exact test
commands. Keep this shared section available for the December 7 or December 10
demo; the same setup and task can be reused.

The task is to submit a fictional city-bike repair inquiry, find its saved ID,
set/clear Needs follow-up while pending, accept and complete it, explain the
saved status/next step, and find the same fields/status/flag after restart.
The detail page is the handoff. It promises no appointment, completion date,
payment, or external notification.

### Reported problem, useful fix, and repeat result

The intake teammate's reported redirect failure is recorded in
[HANDOFF.md](HANDOFF.md#existing-reported-problem-fix-and-retry-state). Registering
`inquiries.detail` on the shared Blueprint fixes that integration dependency.
The actual form submission/redirect/queue test now passes. The original
reporter's human repeat result has not been recorded.

Inspection on December 6 found no separate GitHub issues and no comments or
reviews on PR #5 or #6. Existing PRs and automated results are useful evidence;
they do not establish a completed real peer issue/fix/retest cycle.

| Real review requirement | Evidence/state |
| --- | --- |
| Peer issue: who tried the task, revision, steps, and observation | Pending; use [the peer-review template](.github/ISSUE_TEMPLATE/peer-review.md). |
| Useful fix tied to that peer observation | Pending peer record. The separately reported integration fix is linked above. |
| Same peer's retry and actual result | Pending; the automated passing test is not a human retry. |
| Teammate who checked the fix and result | Pending. |

### Simulated customer story check — separate from real review

This is an **AI-assisted scope/evidence review of the fictional Maya Chen's
written scenario**, not a real client interview, human peer review, or a
completed student-led customer-mode acceptance conversation. It compares the
requested outcomes with code revision `9d217ea` and its actual passing checks.

| Written customer story/change | Evidence and remaining limit |
| --- | --- |
| BB-US-01 Intake | Valid form input saves a generated ID with Pending review; invalid input creates no record. Service boundary checks and the real HTTP form route pass. Human observation pending. |
| BB-US-02 Review | Queue/detail show exact saved fields and creation order; a new app instance using the same SQLite store preserves them. The real peer's manual stop/start task is pending. |
| BB-US-03 Decision | Pending review permits Accepted/Declined, Accepted permits Completed, and terminal or forbidden edits preserve the record. Direct requests are tested with authentication and CSRF. |
| BB-US-04 Handoff | Detail and queue agree on status, with a status-specific next step and unconfirmed preferred-day label. The interface claims no booking, payment, or guaranteed date. Real peer comprehension remains unverified. |
| Agreed Needs follow-up change | Defaults false; pending-only set/clear; visible read-only afterward; preserved through restart. Existing databases migrate without losing records. Team agreement was reported by JoshMathai; separate simulated-customer acceptance remains pending. |

The automated evidence supports the written workflow expectations. Full human
handoff usability, teammate cross-review, and deployed behavior after merge are
still unverified. See the authoritative [customer notes](customer-kit/CUSTOMER-NOTES.md)
for the distinction between discovery agreement, the reported change decision,
implementation evidence, and final acceptance.

### Contributions, checks, and remaining work

| Contribution | Owner/evidence | Who checked it |
| --- | --- | --- |
| Foundation, authentication, deployment | FangzeW1 / Invisible; PRs #2–4 | Existing automated checks; named human cross-review pending. |
| Inquiry form | jmb26243 / grape; PR #5 | Teammate-reported local attempt; integrated form checks pass. Human retry pending. |
| Queue, detail, status and flag interface, migration, integration/handoff evidence | JoshMathai with AI assistance; PR #6 | 109 passing automated checks and image verification; separate human teammate check pending. |
| Final peer review and workflow verification role | Ximena proposed in group discussion; confirmation/evidence pending | Pending. |

Remaining work: merge and redeploy the tested integration; have a real peer run
the handoff task; link their issue, a useful fix, and their repeat result; record
the teammate checker; complete and record the separate simulated-customer
acceptance conversation. Do not replace pending fields with invented results.

Every teammate submits this section's same direct link with one personal
contribution line. For this contribution: “I integrated and tested the repair
inquiry queue, detail, status, and follow-up workflow and prepared reproducible
setup and handoff instructions, with AI assistance.”

## Run locally

From the repository root with Python 3.10 or later:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, use `python -m venv .venv` and activate it with
`.venv\Scripts\Activate.ps1`.

Generate a random signing secret and a Werkzeug scrypt hash. The second command
prompts for the coordinator password without echoing it.

```sh
python -c "import secrets; print(secrets.token_urlsafe(32))"
python -c "from getpass import getpass; from werkzeug.security import generate_password_hash; print(generate_password_hash(getpass('Coordinator password: '), method='scrypt'))"
```

On Bash, copy `.env.example` to `.env`. In your private copy, replace the
placeholders with the generated secret, your chosen username, and the generated
hash. Keep the hash single-quoted so the shell preserves its dollar signs. The
app reads process environment variables. Load the file and start the server:

```sh
set -a
source ./.env
set +a
python -m flask --app bench_bolt run --host 127.0.0.1
```

On PowerShell, set the four variables in the current shell with
`$env:VARIABLE_NAME = 'value'` using the names in `.env.example`, then run the
same Flask command. Keep the plaintext password out of environment variables
and files.

Open http://127.0.0.1:5000/ and choose **Coordinator login**. The app creates
`instance/bench_bolt.sqlite` on first startup and reuses it on subsequent runs.
Use synthetic data and keep the development server on loopback.

Run all tests with `python -m pytest`. Tests use temporary SQLite files and
configure their own credentials where needed.

## Container image and development preview

The **Production image** GitHub Actions workflow runs pytest, builds the
Docker image, and tests the running image for pull requests targeting `main`
and pushes to `main`. After a successful push build, a separate job publishes
that same verified image to `ghcr.io/fangzew1/group-customer-studio` with
GitHub's built-in token. Pull requests publish no images.

- `preview` moves to the most recently published verified image.
- `sha-<full-commit-sha>` identifies a verified build. The workflow refuses to
  overwrite an existing commit tag with different image content. An image
  digest can also be used to pin an exact image.

After the first successful push, a package maintainer must set the GHCR
package visibility to **Public** for anonymous pulls. If a package already
exists, confirm this repository has Actions write access to it. A public image
still requires credentials and a signing secret at runtime. Use synthetic data
for the preview. See [GitHub Packages access and visibility](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility).

## Production deployment

The Compose project runs one Gunicorn worker with a 192 MiB container memory
limit. It runs as UID/GID 10001 and has no published host port. Traefik routes
HTTPS traffic to the app over its existing Docker network. The project owns
its app container and SQLite volume.

### Prepare the droplet

1. Confirm the droplet has enough available memory to run the preview image.
   Confirm the existing Traefik Docker provider is active and identify the
   Docker network, HTTPS entrypoint, and certificate resolver it already uses.
   Check that the hostname and `bench-bolt` Traefik router and service names
   are available. Use the existing network and TLS configuration.
2. Point the proposed hostname `bench-bolt.fwang-is373.lol` at the droplet
   once the team approves it. If publishing an AAAA record, confirm the host
   also serves HTTPS over IPv6.
3. Copy `.env.production.example` to `.env.production` and restrict it with
   `chmod 600 .env.production`. Fill in the hostname, Traefik settings, and
   dedicated production credentials. Use the secret and hash generation
   commands above and keep the hash single-quoted. Keep the file out of Git
   and Docker build contexts. Startup requires valid credentials and a signing
   secret. HTTPS is required for the secure production session cookie.

See the [Traefik Docker provider reference](https://doc.traefik.io/traefik/v3.5/reference/routing-configuration/other-providers/docker/)
for routing labels and shared network selection.

### Start and verify Bench & Bolt

From the checked-out deployment revision, use the project-specific Compose file
and environment for every command. Compose pulls the published `preview` tag
by default. Set `BENCH_BOLT_IMAGE` in `.env.production` to deploy a specific
verified SHA tag or digest. Use quiet configuration validation so Compose does
not print the resolved secrets.

```sh
docker compose --env-file .env.production -f compose.production.yaml config --quiet
docker compose --env-file .env.production -f compose.production.yaml up -d --pull always --wait
docker compose --env-file .env.production -f compose.production.yaml ps
curl --fail --show-error https://bench-bolt.fwang-is373.lol/healthz
```

Use the configured hostname if it differs from the example. The health endpoint
returns only `{"status":"ok"}` and checks HTTP liveness. Open the homepage over
HTTPS and verify coordinator login and logout. Check that the other production
applications still respond. HTTPS redirection from port 80 follows the droplet's
existing Traefik configuration.

For diagnostics, use `docker compose --env-file .env.production -f compose.production.yaml logs --tail=100 app`.
To stop just Bench & Bolt, use the same Compose options with `stop app`.
To roll back, set `BENCH_BOLT_IMAGE` to the known-good
`ghcr.io/fangzew1/group-customer-studio:sha-<full-commit-sha>` or digest and rerun
the same `up` and verification commands. Keep the Compose project name and
SQLite volume. Back up the database and check schema compatibility before
switching images.

### SQLite and backups

The named volume `bench-bolt_sqlite_data` stores `bench_bolt.sqlite` under
`/app/instance`. A fresh volume is initialized from the image's UID/GID 10001
data directory. If restoring into an existing volume, ensure that UID/GID
10001 can write both the database file and its directory. Regular container
recreation preserves the volume. Avoid `docker compose down -v` or volume
pruning on the shared droplet.

Back up the database before upgrades and on a regular schedule. For a consistent
snapshot while the app is running, use SQLite's backup API and keep the backup
in protected storage outside the container volume. For example:

```sh
umask 077
docker compose --env-file .env.production -f compose.production.yaml exec -T app python -c 'import sqlite3; source = sqlite3.connect("/app/instance/bench_bolt.sqlite"); snapshot = sqlite3.connect("/tmp/bench-bolt-backup.sqlite"); source.backup(snapshot); snapshot.close(); source.close()'
docker compose --env-file .env.production -f compose.production.yaml cp app:/tmp/bench-bolt-backup.sqlite "./bench-bolt-$(date +%Y%m%d-%H%M%S).sqlite"
docker compose --env-file .env.production -f compose.production.yaml exec -T app rm /tmp/bench-bolt-backup.sqlite
```

See [Docker volume documentation](https://docs.docker.com/engine/storage/volumes/)
for volume lifecycle and restore guidance.

### Login throttling

The coordinator account allows 10 login submissions with valid CSRF tokens per
five-minute window, starting with the first attempt. Successes and failures
consume the same budget. The server stores the counter in SQLite and returns
HTTP 429 with `Retry-After` when the budget is exhausted. Cookies, usernames,
source IPs, and forwarded headers cannot change the shared limit. Restarting the
app preserves it when the same database is mounted.

Anyone can exhaust the shared budget and briefly block coordinator login.
The limit applies only to password verification. It leaves signed-in sessions
alone and provides no general traffic filtering or protection across separate
databases. Run one app replica with its local SQLite volume.
