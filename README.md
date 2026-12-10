# Bench & Bolt — Repair Inquiry Queue

**Bench & Bolt** is a team-built, fictional bike-repair-shop application for NJIT IS218. It gives shop staff one place to record repair inquiries, review saved details, and track each request through a controlled workflow. The project uses **synthetic customer data**, not real rider information.

**[Try the live application](https://bench-bolt.fwang-is373.lol/)** · **[Project specification](SPEC.md)** · **[Developer guide](DEVELOPER.md)** · **[Peer-review issues](https://github.com/FangzeW1/Group-Customer-Studio/issues)**

> The landing page is public, but the inquiry form, queue, detail pages, and status actions require a coordinator login. Demo credentials are not published in this repository.

## What the application does

- **Staff intake:** A coordinator submits a rider label, bike type, problem description, and optional preferred day. The system validates the fields and assigns a unique inquiry ID.
- **Persistent queue and detail:** Inquiries are saved in SQLite, appear in creation order, and can be opened to review their exact saved information.
- **Controlled decisions:** An inquiry starts as **Pending review**. It can become **Accepted** or **Declined**; only an Accepted inquiry can become **Completed**. Completed and Declined records are closed. Invalid transitions are rejected without modifying the saved record.
- **Needs follow-up:** While an inquiry is Pending review, staff can set or clear a separate follow-up flag. After the status changes, the flag remains visible but cannot be edited.
- **Clear handoff:** Queue and detail pages show the saved status and relevant next step. A preferred day is **not a confirmed appointment**; the prototype does not schedule visits, take payments, or send notifications.
- **Protected access:** Coordinator authentication, CSRF checks on writes, protected inquiry routes, secure production session cookies, and SQLite-backed login throttling.

The project follows **Option A (staff-entered intake)** in [SPEC.md](SPEC.md). It does not offer direct public rider submission.

## Technology

| Layer | Implementation |
| --- | --- |
| Web server and application | Python, Flask, Jinja templates, HTML, CSS and JavaScript |
| Data storage | SQLite with validation, transaction-backed updates, and an additive migration for the follow-up field |
| Authentication and security | Single coordinator account, Werkzeug scrypt password hashes, Flask signed sessions, CSRF tokens, and rate-limited login attempts |
| Testing | pytest, HTTP workflow and permission checks, persistence/restart checks, database validation and migration tests |
| Deployment | Docker, Gunicorn, Traefik HTTPS, a persistent Docker volume, and GitHub Actions verification/publishing to GHCR |

## Project status — December 9, 2026

The integrated intake and coordinator workflows were merged through [PR #10](https://github.com/FangzeW1/Group-Customer-Studio/pull/10). **123 automated tests passed** after integration; the production workflow [verified and published the image](https://github.com/FangzeW1/Group-Customer-Studio/actions/runs/47753220781). The integrated build was deployed to the [live site](https://bench-bolt.fwang-is373.lol/) on December 7, with container health, HTTPS, SQLite integrity, and follow-up-field migration checked. The database and configuration were backed up before upgrading.

On December 9 (Eastern time), [PR #15](https://github.com/FangzeW1/Group-Customer-Studio/pull/15) introduced a workshop-inspired responsive interface, illustrated bicycle landing page, clearer coordinator entry points and simplified navigation. The changes were limited to two templates and shared CSS; authentication, inquiry services, database schema and deployment configuration in the repository were unchanged. Pull-request and production-image CI passed, and the updated interface was deployed after backing up the production configuration and SQLite database. The live appearance was checked in a browser.

Automated verification and deployment do **not** by themselves establish real-user acceptance. Independent teammate testing and final acceptance evidence were still being collected at the time of this update.

## Team contributions

These descriptions reflect work recorded in the repository, rather than assigning credit for unverified work.

- **FangzeW1 / Invisible — foundation, security, integration, interface polish and deployment:** Set up the Flask application, shared inquiry services and SQLite database; implemented coordinator login, sessions, CSRF and persistent login throttling; prepared the original customer discovery/specification; configured Docker, Gunicorn, Traefik and image CI; integrated teammates' work, tested the inquiry lifecycle, and deployed the merged application. Designed and implemented the final workshop-themed interface polish in [PR #15](https://github.com/FangzeW1/Group-Customer-Studio/pull/15). Implemented database validation improvements from [Issue #7](https://github.com/FangzeW1/Group-Customer-Studio/issues/7), and reviewed/retested the intake usability changes from [Issue #8](https://github.com/FangzeW1/Group-Customer-Studio/issues/8).
- **Joseph (jmb26243 / grape) — intake interface:** Developed the repair inquiry form, field-level errors, preservation of entries after invalid submissions, and redirect to the saved inquiry. Improved required/optional indicators and added a live description character counter after peer feedback. See [PR #5](https://github.com/FangzeW1/Group-Customer-Studio/pull/5) and [Issue #8](https://github.com/FangzeW1/Group-Customer-Studio/issues/8).
- **JoshMathai — coordinator workflow:** Built the queue/detail interface, status actions, follow-up workflow, migration and associated lifecycle checks, with AI assistance documented in the original handoff. See [PR #6](https://github.com/FangzeW1/Group-Customer-Studio/pull/6) and [PART3.md](PART3.md).
- **Ximena — independent testing:** Assigned/proposed verification work; the specific completed checks and results should be added when documented rather than assumed.

See [PR #10](https://github.com/FangzeW1/Group-Customer-Studio/pull/10), the [peer-review issues](https://github.com/FangzeW1/Group-Customer-Studio/issues), and [CUSTOMER-NOTES.md](customer-kit/CUSTOMER-NOTES.md) for development history, simulated customer decisions, and evidence still awaiting confirmation.

## Run locally

Requires Python 3.10 or later. For a straightforward local demo with generated temporary credentials and fictional example inquiries:

```sh
git clone https://github.com/FangzeW1/Group-Customer-Studio.git
cd Group-Customer-Studio
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python preview_part3.py --database instance/local-preview.sqlite
```

On Windows PowerShell, replace `.venv/bin/python` with `.\\.venv\\Scripts\\python.exe` and use `python -m venv .venv` to create the environment.

Open **http://127.0.0.1:5055/** and sign in with the `preview-coordinator` username and generated password printed in the terminal. The password changes with each launch; using the same SQLite file keeps your saved synthetic inquiries.

Run the automated suite from the repository root:

```sh
.venv/bin/python -m pytest -q
```

For a more detailed local handoff task, see [HANDOFF.md](HANDOFF.md). Some historical handoff/checkpoint documents describe an earlier branch or test count; the integrated deployment and verification results above supersede those snapshots.

## Deployment and operations

The [production Compose file](compose.production.yaml) runs one non-root Gunicorn worker with a **192 MiB** app-container memory limit. An existing Traefik network provides HTTPS; the app exposes no host port. SQLite lives in the persistent `bench-bolt_sqlite_data` volume. Deployment requires a production signing secret, coordinator username, scrypt password hash, hostname, and Traefik configuration supplied outside Git.

The GitHub Actions **Production image** workflow tests and smoke-checks changes, then publishes a verified image to `ghcr.io/fangzew1/group-customer-studio` on pushes to `main`. The `preview` tag tracks the latest published build, while commit-specific `sha-...` tags or digests support pinned deployments and rollback.

For an already configured host, the commands are:

```sh
docker compose --env-file .env.production -f compose.production.yaml config --quiet
docker compose --env-file .env.production -f compose.production.yaml up -d --pull always --wait
docker compose --env-file .env.production -f compose.production.yaml ps
curl --fail --show-error https://bench-bolt.fwang-is373.lol/healthz
```

**Back up the SQLite database and deployment configuration before upgrades or rollbacks.** Preserve the named volume; do not use `docker compose down -v` on the deployment. See [.env.production.example](.env.production.example), [DEVELOPER.md](DEVELOPER.md), and [compose.production.yaml](compose.production.yaml) for configuration and implementation details. Never commit production secrets or real customer data.

## Further documentation

- [SPEC.md](SPEC.md): original user stories, status rules, acceptance checks and agreed follow-up change.
- [DEVELOPER.md](DEVELOPER.md): database/service layer, routes, security and testing guidance.
- [PART3.md](PART3.md): coordinator interface checkpoint and design decisions.
- [HANDOFF.md](HANDOFF.md): repeatable synthetic task for another tester, with historical verification context.
- [Customer notes](customer-kit/CUSTOMER-NOTES.md): fictional customer discovery, scope decisions and acceptance/evidence boundaries.
