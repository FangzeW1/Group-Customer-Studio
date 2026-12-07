# Bench & Bolt repair inquiry queue

This specification is authoritative for the fictional IS218 Bench & Bolt project. Option A and the four stories reflect discovery between one participating student and simulated shop owner Maya Chen. Full team approval is pending. Checks were unverified at discovery; current automated evidence is recorded in [Integrated Build](README.md#integrated-build) and [Improve and Hand Off](README.md#improve-and-hand-off). Real peer review and final customer acceptance remain separate. See the [discovery record](customer-kit/CUSTOMER-NOTES.md).

## Objective, users and options

Give shop coordinators a single persistent queue for repair inquiries now received on paper and through messages. Coordinators record and review inquiries, update their status and explain the next step.

| Option | Users and workflow | Tradeoff |
| --- | --- | --- |
| **A · Staff intake (proposed, pending full team approval)** | The coordinator enters walk-in inquiries and manages the queue. Riders give their details to staff. | One operating role and a smaller interface give staff more control over the consistency of incoming information. Direct online rider submission is outside this option. |
| **B · Rider intake** | Riders submit the same inquiry through a separate public form and receive a receipt. The coordinator manages the queue. | Direct online submission adds an interface and requires permission separation between riders and staff. |

## User stories

| ID | Story | Outcome |
| --- | --- | --- |
| BB-US-01 | Intake | As the coordinator under Option A, I can submit a valid inquiry and receive its generated ID and Pending review status. Invalid input creates no record. |
| BB-US-02 | Review | As a coordinator, I can find the inquiry and its exact saved values in the queue, including after restart. |
| BB-US-03 | Decision | As a coordinator, I can accept or decline a pending inquiry and record completion of an accepted repair. Forbidden changes leave the stored record unchanged. |
| BB-US-04 | Handoff | As a coordinator, I can use the detail or receipt to communicate the same status as the queue and a clear next step without any booking or payment claim. |

## Data and validation

| Field | Requirement |
| --- | --- |
| Inquiry ID | Required, generated and unique per inquiry. |
| Rider label | Required synthetic label. The scenario sets no format or length limit. |
| Bike type | Required. Exactly one of `city`, `road` or `other`. |
| Problem description | Required written text of 1–240 characters inclusive. Reject empty and whitespace-only descriptions. |
| Preferred day | Optional text, up to 40 characters inclusive. Label it “Preferred day (not a confirmed appointment)”. It carries no appointment or completion promise. |
| Status | Required. Initialize to Pending review and enforce the transitions below. |
| Creation order | Required. Record the relative order in which inquiries were created. |

Reject invalid intake without creating a record.

## Status rules

| Status | Meaning and next step | Allowed transitions |
| --- | --- | --- |
| Pending review | The shop received the inquiry. The coordinator reviews it and decides whether to take the job. | Accepted or Declined |
| Accepted | The shop agreed to take the job. Staff record completion once the repair is finished. Acceptance reserves no time and incurs no charge. | Completed |
| Declined | The shop will not take the job. The inquiry is closed. | None |
| Completed | Staff recorded that the repair is finished. The inquiry is closed. | None |

Reject all transitions outside the table, including Pending review → Completed, reversals and changes from either terminal status. A rejected transition leaves the stored record unchanged.

## Storage and access

Save inquiries and status changes in a persistent store. Reloading and starting a new application instance against the same store must preserve IDs, field values, creation order and statuses. The queue and detail or receipt must reflect the same stored inquiry.

A local staff-only prototype may rely on the trusted coordinator. If the coordinator application is publicly reachable under either option, enforce coordinator permissions on the server for private queue and staff-only detail access and for coordinator writes. Deny direct requests without coordinator permission. If included, the public rider form may submit inquiries and show a receipt. It must have no ability to change status or read the private full queue.

## Acceptance checks

Record the chosen revision, reproducible setup, expected results and actual results.

1. **BB-AC-01 · Valid intake (BB-US-01).** Submit a synthetic rider label, a `city` bike and a one-character nonblank description with no preferred day. Verify a generated ID, Pending review and a new queue record. Submit another valid inquiry with a 240-character description and 40-character preferred day. Verify a distinct ID, the saved values and a clearly unconfirmed preference.
2. **BB-AC-02 · Invalid intake (BB-US-01).** In separate submissions, omit the rider label or bike type, use an unsupported bike type, omit the description or send it empty or whitespace-only, exceed 240 description characters, or exceed 40 preferred-day characters. Keep other fields valid. Verify rejection and no new queue record for each attempt.
3. **BB-AC-03 · Allowed transitions (BB-US-03).** Move one Pending review inquiry to Accepted and then Completed. Move another Pending review inquiry to Declined. Verify the saved status after each action.
4. **BB-AC-04 · Forbidden transitions (BB-US-03).** Attempt Pending review → Completed, Accepted → Declined and a change from each terminal status. Verify rejection and compare the stored values and status with their values before each attempt.
5. **BB-AC-05 · Queue and handoff (BB-US-02, BB-US-04).** Find an inquiry by its ID in the queue and compare its saved values with the submission. Compare queue and detail or receipt statuses after intake and each allowed update. Verify a next step appropriate to the status and no claim of confirmed booking, a guaranteed completion date or payment.
6. **BB-AC-06 · Reload and restart (BB-US-02, BB-US-03).** Create inquiries in a known order and accept one. Reload, then stop the app and start a new instance using the same store. After both operations, verify the same IDs, values, creation order and statuses. Verify that the accepted inquiry's detail agrees with the queue.
7. **BB-AC-07 · Public permissions, if applicable (BB-US-03).** Send direct requests without coordinator permission to read the private queue or staff-only detail and to perform coordinator writes. Verify denial with no disclosure or mutation. Verify that a permitted coordinator can perform these actions. If the rider form is included, verify that a rider can submit and receive a receipt while private queue reads and status changes are denied.

## Scope boundaries

### Reported team agreement: Needs follow-up change

On December 6, 2026, JoshMathai reported that the team agreed to implement the
scenario's single follow-up change. See [the change record](customer-kit/CUSTOMER-NOTES.md#change-request-needs-follow-up).
Separate simulated-customer acceptance and human cross-review remain pending.

`needs_follow_up` is a boolean separate from status. It defaults false for new
and migrated inquiries. Coordinators can set or clear it only while the latest
saved status is Pending review. After acceptance, decline, or completion, its
saved value remains visible and read-only. Queue and detail must agree before
and after restart. It sends no external message and changes no status rule.
Forbidden flag changes leave the whole saved record unchanged. Existing stores
must migrate without losing IDs, original fields, order, statuses, or login state.

**BB-AC-08:** Check false by default; set, clear, and set again while pending;
restart and compare queue/detail; accept/complete or decline and verify both
saved flag values are visible read-only. Direct changes after pending must
return 409 unchanged. Check authorization, CSRF, invalid/missing values, stale
pages, missing IDs, an old database migration, and repeated startup.

### Original slice boundaries

Use synthetic records only, with no real contact details. The proposed slice covers staff intake, review, decisions and handoff. Defer rider submissions under Option A. Appointment scheduling, a customer portal, photographs, completion questionnaires, quotes, payments, inventory and external messages are outside this slice.

## Outstanding team decisions

- Confirm the roster and obtain full team approval for Option A, the four stories and the discovery agreements.
- Choose the stack, hosting and public reachability. If publicly reachable, agree on how to enforce and verify coordinator permissions.
- Agree on layout, synthetic fixture labels and error placement.
- Confirm the protected finishing week from the section schedule. Assign design, development and QA owners and cross-reviewers.
