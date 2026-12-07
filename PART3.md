# Part 3: Inquiry queue and detail pages

Implemented by **JoshMathai with AI assistance**.

This contribution implements the coordinator review and handoff screens on top
of the existing Flask/SQLite foundation. This local integration includes the
teammate's Part 2 intake form from PR #5, revision `697e6af`. The form remains
their contribution; Part 3 supplies the queue, detail, and status screens.

## Quick local preview

Use Python 3.10 or later. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python preview_part3.py
```

On Windows use `python` instead of `python3`, then activate with
`.venv\Scripts\Activate.ps1` in PowerShell.

Open the printed URL, choose **Coordinator login**, and enter the username and
random password printed in the terminal. Choose **Open inquiry queue**. This
preview binds to localhost and uses synthetic records, a separate persistent
`instance/part3-preview.sqlite` file, and new credentials on each launch. It
adds two examples only when the selected store is empty. Stop with Ctrl+C and
run the same command to check persistence; sign in using the newly printed
password. To begin with a new store, pass an unused path:
`python preview_part3.py --database instance/another-preview.sqlite`.

The default URL is `http://127.0.0.1:5055/`. Startup prints a loading message
before importing Flask. The first launch may take longer while Python loads
its packages. If a previous command is still blank, stop it with Ctrl+C and
run `python -u preview_part3.py`. If the port is occupied, use
`python -u preview_part3.py --port 5056` and open the URL printed for that port.

For the normal team application and deployment, follow [README.md](README.md).
The preview helper is a local demonstration, not the production entry point.

## What this part provides

- `GET /inquiries`: saved inquiries in creation order, with generated ID,
  rider label, bike type, full problem, preferred day, and current status.
- `GET /inquiries/<id>`: the same saved values, an appropriate next step, and
  allowed status actions. Unknown IDs return 404.
- `POST /inquiries/<id>/status`: uses the existing status service. Success
  redirects to detail with HTTP 303. Forbidden or stale changes return HTTP
  409 and show the current record without changing it. Missing IDs return 404.
- Pending review permits Accepted or Declined; Accepted permits Completed;
  terminal inquiries have no status buttons.
- Existing server-side coordinator permissions and CSRF protection apply.
- Shared, responsive templates preserve submitted whitespace, escape customer
  text, and label the preferred day as an unconfirmed preference.

## Integration with Part 2

The factory registers the shared `inquiries` Blueprint once. Part 2 uses the existing
`create_inquiry` service, then redirect to the saved record:

```python
inquiry = create_inquiry(
    rider_label=request.form.get("rider_label"),
    bike_type=request.form.get("bike_type"),
    problem_description=request.form.get("problem_description"),
    preferred_day=request.form.get("preferred_day"),
)
return redirect(
    url_for("inquiries.detail", inquiry_id=inquiry["id"]), code=303
)
```

The existing Part 2 handler, template, and CSRF field are preserved. Its
`inquiries.detail` redirect now resolves to Part 3's saved detail route.
The intake paths are `GET /inquiries/new` and `POST /inquiries`; the queue
uses `GET /inquiries`. Navigation links connect the form and queue. Review 3's
follow-up change adds one boolean column through an automatic additive migration.
No additional dependency is required.

The downloadable Part 3 patch is based on PR #5 revision `697e6af`. Apply it
after that form revision is present, using `git apply --check` before
`git apply`. The ZIP contains the complete local integration. The latest
remote main checked during this work is still `985a78e`; PR #5 is not merged
there. Neither the patch nor the ZIP changes the live deployment.

## A small pattern to explain

The pages use a **service-layer pattern**: routes handle HTTP requests and call
the existing inquiry functions; those functions own storage, validation, and
status rules; Jinja templates render their results. The same
`ALLOWED_TRANSITIONS` table determines visible buttons and validates writes.
This keeps the interface and stored workflow consistent, including when a
coordinator submits an old page after another tab has changed the status.

The queue and detail templates also share one saved-fields macro, so their
field labels and values stay consistent.

## Verification and classmate task

Run `python -m pytest` from the repository root. The focused Part 3 tests are
in [tests/test_coordinator.py](tests/test_coordinator.py). They verify exact
saved values, ordering, queue/detail agreement, a new app instance using the
same SQLite file, status transitions, stale submissions, authorization, CSRF,
escaping, empty state, and missing IDs. The foundation tests separately
check invalid intake and unchanged storage. Additional HTTP integration tests
submit through the actual Part 2 form, follow its detail redirect, compare the
queue, restart against the same store, and reject invalid or unauthorized
submissions without saving records.

Current integration result on December 6, 2026: **109 passed locally and on
GitHub Actions** at code revision `9d217ea`, against main `985a78e`, teammate
form `697e6af`, and these Part 3/Review 3 changes. The checks cover the actual form's successful 303 redirect,
saved detail and queue, invalid intake returning 422 without saving, restart,
and authentication/CSRF protection. All automated checks use isolated
synthetic SQLite records. Automated testing and AI review are separate from
human cross-review. The local preview health endpoint has been checked;
a complete visual browser trial remains a manual check.

Give a real classmate this task: “Choose New inquiry, submit a request for
Synthetic Classmate A with a city bike and squeaky brakes, find its generated
ID in the queue, open its saved details, explain whether a preferred day is
booked, accept the inquiry, and return to the queue to check its status.”
Then restart the preview and verify
the same inquiry and status. Record the person's name, what they tried, what
they observed, what changed, and their retest. **A real classmate has not yet
performed this check.** Automated checks and AI review do not satisfy it.

The fictional customer Maya Chen's input is simulated, as recorded in
[customer-kit/CUSTOMER-NOTES.md](customer-kit/CUSTOMER-NOTES.md). Do not label
that input as a real classmate test.

Suggested personal contribution line after you review and run this work:

> I implemented the coordinator inquiry queue and detail pages, connected
> permitted status actions to the shared service, and checked saved values,
> restart persistence, invalid transitions, and coordinator access.

## Team submission still needed

Merge the Part 2 and Part 3 integration and have the deployment owner redeploy.
Assign and record each teammate's work and human cross-reviewer. Complete
the real classmate task, confirm the team's scope, and add the deployed app
and relevant GitHub issue/test link to the README's First Working Slice
section. Every teammate should submit that shared section's direct URL and
their own accurate contribution line. The implementation is prepared in
[PR #6](https://github.com/FangzeW1/Group-Customer-Studio/pull/6) for GitHub review. It has not been deployed or
tested by a real classmate.
