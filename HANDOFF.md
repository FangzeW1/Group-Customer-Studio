# Bench & Bolt: run and check the customer task

Prepared by **JoshMathai with AI assistance**. This is a fictional repair-shop
prototype. Use synthetic rider records. The integrated code is in
[PR #6](https://github.com/FangzeW1/Group-Customer-Studio/pull/6); the live team
preview still needs the owner to merge and redeploy these changes.

## Setup on another person's computer

Install Git and Python 3.10 or later. On macOS/Linux, run:

```sh
git clone --branch codex/part3-inquiry-queue https://github.com/FangzeW1/Group-Customer-Studio.git
cd Group-Customer-Studio
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -u preview_part3.py --database instance/peer-review.sqlite
```

On Windows PowerShell, use the same clone and `cd` commands, followed by:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -u preview_part3.py --database instance/peer-review.sqlite
```

Open `http://127.0.0.1:5055/`, choose **Coordinator login**, and use
`preview-coordinator` and the random password printed in that terminal. Keep
the terminal running. Credentials change every launch; the database path above
preserves the saved inquiries. The local preview creates two synthetic examples
only if the store is empty. No production credentials or `.env` file are needed.

The first launch prints a loading message before importing Flask. If a package
is missing, run the installation command with the same virtual-environment
Python. If 5055 is occupied, append `--port 5056` and use the printed URL.
Do not run both startup commands at once. Stop the app with Ctrl+C.

If the folder already exists, use that checkout and inspect `git status` before
pulling; keep any local work. Record `git rev-parse --short HEAD` in the review.

## One task for the real peer

Act as the shop coordinator handling one repair inquiry:

1. Choose **New inquiry**. Enter rider label **Synthetic Peer Rider**, bike
   type **City**, problem **Rear brake squeaks when stopping.**, and preferred
   day **Monday afternoon**. Submit and note the generated inquiry ID.
2. Open **Inquiry queue**. Find that ID and open its detail. Compare the saved
   values and Pending review status. Explain whether Monday is a booked slot.
3. Choose **Mark needs follow-up**. Check that queue and detail both show Yes.
   Clear it, then mark it again. The status should still be Pending review.
4. Accept the inquiry, then mark it completed. Explain the handoff from the
   detail page's status and next step. Check that the flag is still Yes and
   read-only, and that the closed inquiry has no status action buttons.
5. Stop the app with Ctrl+C. Run the exact same startup command using the same
   database path. Sign in with the new terminal password and find the same ID.
   Check the saved fields, Completed status, and follow-up flag in both views.
6. Record any step where you hesitated or got an unexpected result. File a
   real issue using [the peer-review template](.github/ISSUE_TEMPLATE/peer-review.md).
   After a useful fix, repeat the same task and record what actually happened.

Until this branch is merged, copy the linked template into a new GitHub issue;
it may not yet appear in the default branch's issue-template chooser.

Expected handoff: the detail and queue agree that staff recorded the repair
finished. The request is closed. The preferred day is unconfirmed; the app
does not book an appointment, promise a date, charge money, or send a message.

## Automated checks another person can repeat

In another terminal at the repository root on macOS/Linux:

```sh
.venv/bin/python -m pytest tests/test_coordinator.py::test_review3_request_lifecycle_and_handoff_survive_restart -q
.venv/bin/python -m pytest -q
```

On Windows, replace `.venv/bin/python` with `.\.venv\Scripts\python.exe`.
The lifecycle test includes direct forbidden HTTP requests: Pending review to
Completed, changing a terminal status, and editing the follow-up flag after
Pending review. Each is rejected with 409 and preserves the stored record.
Those actions are not offered as buttons in the UI.

Verified code revision `9d217ea`: **109 tests passed locally and on GitHub**;
the [same verification run](https://github.com/FangzeW1/Group-Customer-Studio/actions/runs/47731998552)
passed the production image build/smoke test. Tests use separate temporary
databases; they do not reset the peer-review database. An automated fresh-app
instance check is distinct from the real peer's manual stop/start task above.

## Existing reported problem, fix, and retry state

The intake teammate reported a local submission failure in the group messages
provided by JoshMathai: `BuildError: Could not build url for endpoint 'inquiries.detail'`.
The form in [PR #5](https://github.com/FangzeW1/Group-Customer-Studio/pull/5)
saved the inquiry but depended on the separately implemented detail endpoint.

The useful integration fix in [PR #6](https://github.com/FangzeW1/Group-Customer-Studio/pull/6)
registers intake and coordinator views on one `inquiries` Blueprint, including
`inquiries.detail`. The automated retry submits the real form, follows its 303
redirect, and compares saved detail/queue values; it passes. This is actual
integration evidence, not a claim that the original reporter repeated the task.

GitHub inspection on December 6, 2026 found six PRs, no separate issues, and no
comments/reviews on PR #5 or #6. **The original reporter's human retry, a real
peer issue/fix/retest link, and a teammate's recorded cross-review remain
unrecorded.** Fill them with observed results, not the assignment's example.

## Simulated scope check

The [Improve and Hand Off section](README.md#improve-and-hand-off) maps the
fictional Maya Chen's written stories to actual implementation and test
evidence. It is labeled as an AI scenario/evidence review. It does not claim
a real customer interview or a completed student-led customer-mode acceptance
conversation. Real peer observations belong in their issue and remain separate.
