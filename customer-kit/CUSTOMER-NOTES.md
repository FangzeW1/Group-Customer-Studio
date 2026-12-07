# Our simulated customer agreement

This is fictional customer practice, not a real client interview. One file per
team. Replace Pending only after a real team decision or observed result.

- Team members / shared repository: Four members; roster Pending. [Group-Customer-Studio](https://github.com/FangzeW1/Group-Customer-Studio).
- Selected scenario file and customer: [Bench & Bolt repair inquiry queue](scenarios/repair-shop.md); Maya Chen (fictional).
- Current stage / next conversation: Initial discovery completed December 6, 2026 with one student and the simulated customer. The integrated implementation and agreed follow-up change are now in PR #6 and have automated verification; team review, real peer trial, merge/deployment, and simulated-customer acceptance remain pending.
- Authoritative spec link: [SPEC.md](../SPEC.md).
- Protected finishing week starts: Pending; check the section schedule.

## Discovery and scope

- Customer need / intended user: One persistent queue for shop coordinators to record, review and update repair inquiries currently received through paper and messages.
- Two scope options compared: A — staff enter and manage inquiries; B — riders submit through a separate public form and staff manage the queue. B adds a public interface and permission separation.
- Selected option and our reason / tradeoff: **Proposed: A (staff intake); full team approval Pending.** The participating student prefers consistent staff-entered information and better control over incoming inquiries. A reduces interface complexity but removes direct online rider submission. Maya accepted the proposal subject to team agreement.
- Four stories agreed between the participating student and simulated customer. Full team approval is Pending. See [SPEC.md](../SPEC.md) for BB-US-01 (Intake), BB-US-02 (Review), BB-US-03 (Decision) and BB-US-04 (Handoff). Checks were unverified at discovery; current automated evidence is recorded under Final acceptance below and in the README, separately from human observations.
- Deferred features and the synthetic-data boundary are recorded in [SPEC.md](../SPEC.md).
- Discovery agreements: The participating student and simulated Maya agreed on the preferred-day label and nonblank written problem description (BB-US-01), persistence (BB-US-02), and trusting staff to record completion (BB-US-03). Team approval is Pending. The proposed restart check is recorded as BB-AC-06 in [SPEC.md](../SPEC.md).
- Open questions: Full team approval, technology stack, hosting and public reachability, protected finishing week, and work allocation are Pending. See the outstanding decisions in [SPEC.md](../SPEC.md).
- Design/development/QA owners and cross-reviewers: Pending; link the team plan.

## Change request: Needs follow-up

- Source: The scenario's single fictional change, a Needs follow-up boolean separate from inquiry status. This section records the team's reported decision and implementation; it is not an invented customer conversation.
- First working slice and actual check links: [PR #6](https://github.com/FangzeW1/Group-Customer-Studio/pull/6), [First Working Slice](../README.md#first-working-slice), and [Integrated Build](../README.md#integrated-build).
- Change introduced / team impact estimate: One stored boolean and legacy-store migration, one protected write operation, queue/detail display and pending-only controls, plus persistence/permission/state tests. Existing status rules remain unchanged. The protected finishing-week start is still unconfirmed.
- Implement / defer decision and reason: **Implement**, explicitly reported by JoshMathai in this chat on December 6, 2026: “We agreed to implement it.” The implementation follows the scenario's bounded flag rules; no extra status or automatic messaging is added.
- Customer's simulated scope agreement: The requested behavior is defined in the scenario. A separate simulated-customer review/acceptance conversation has not been recorded and remains Pending.
- Actual implementation / check evidence: `set_follow_up`, the protected follow-up POST, shared saved-field display, pending-only controls, and additive SQLite migration are implemented in this branch. Automated results are linked in [Integrated Build](../README.md#integrated-build) and PR #6. Real peer and teammate checks are separate and Pending.

## Final acceptance: Pending

- Chosen revision / reproducible setup: Code revision `9d217ea`; install requirements and run `python -m pytest -q`. See [Integrated Build](../README.md#integrated-build) for the targeted lifecycle command and the linked GitHub run.
- Happy path, rejected action and restart evidence: 109 tests passed locally and on GitHub Actions on December 6, 2026, including a city-bike HTTP submission, saved queue/detail, pending-only follow-up, rejected Pending review → Completed, accepted/completed handoff, and a new app instance using the same store. Real human/deployed-server restart observations remain separate and Pending.
- Simulated customer's acceptance / remaining gaps: [Improve and Hand Off](../README.md#improve-and-hand-off) contains a labeled AI-assisted comparison of Maya's written stories with the passing test evidence. This is a scenario/evidence review; a separate student-led customer-mode acceptance conversation is still Pending. It is not real client validation.
- Real peer issue, meaningful change and retest: GitHub inspection on December 6 found no separate issues and no comments/reviews on PR #5 or #6. The intake teammate's reported redirect failure is documented in [HANDOFF.md](../HANDOFF.md#existing-reported-problem-fix-and-retry-state), with the implemented fix and actual passing automated retry. The real peer issue, same-person retry, and named teammate cross-review remain unrecorded; AI is not a peer.
- Each member's actual contribution and AI/starter help: See the evidence-backed contribution table in [Improve and Hand Off](../README.md#contributions-checks-and-remaining-work). JoshMathai's work is labeled with AI assistance; the proposed QA assignment and human checkers remain pending confirmation.

Keep proposed, agreed, implemented and checked distinct. A recorded agreement
is not a passing test. A passing test is not evidence of a real human review.
