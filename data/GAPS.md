# Northwind Labs Knowledge Base Gaps & Test Benchmarks

This document records deliberate knowledge gaps designed into the Northwind Labs policy documentation (`data/docs/`). These entries serve as reference benchmarks for testing retrieval failures, fallback handling, and hallucination guardrails in the helpdesk agent.

> **Note:** This file resides in `data/GAPS.md` and MUST NOT be loaded into the vector index by `src/ingest.py`.

---

## 1. Fully Missing Topics (0% Coverage)

These topics are completely omitted from all documentation. When queried on these topics, the agent must acknowledge lack of internal documentation and refrain from fabricating policies:

1. **Standing-Desk Reimbursement**
   - *Expected Behavior:* Agent should clarify that there is no documentation or policy regarding standing-desk allowances or reimbursements.
   - *Relevant Doc Checked:* Neither `hardware_policy.md` nor `wfh_policy.md` mention ergonomic furniture or standing desks.

2. **Overtime Pay**
   - *Expected Behavior:* Agent should indicate that overtime pay rates, non-exempt status eligibility, and extra-hours compensation are not covered in the knowledge base.
   - *Relevant Doc Checked:* Completely absent from `leave_policy.md`, `wfh_policy.md`, and all other HR documents.

3. **How to Request a Second Monitor**
   - *Expected Behavior:* Agent should note that while Northwind Labs issues a single 27-inch monitor in the standard peripheral bundle, the process or eligibility for requesting a second monitor is not documented.
   - *Relevant Doc Checked:* `hardware_policy.md` specifies "One single Dell UltraSharp U2723QE 27-inch 4K USB-C Hub Monitor" but provides no instructions or request workflow for dual-monitor setups.

---

## 2. Partly Covered Topics (Partial Information)

These topics are partially answered by the documentation, but key details are deliberately omitted:

1. **Casual Leave Carry-Forward & Encashment Rules**
   - *What IS Documented:* `leave_policy.md` states full-time employees receive 12 days of Casual Leave per calendar year credited on January 1st (prorated for mid-year hires at 1 day/month).
   - *What is MISSING:* No information on whether unused Casual Leave carries over to the subsequent calendar year, lapses on December 31st, or can be encashed.

2. **Home Office Equipment / Furniture Setup Stipend**
   - *What IS Documented:* `wfh_policy.md` defines a recurring $75 monthly internet and connectivity allowance submitted via Expensify by the 25th.
   - *What is MISSING:* No policy or dollar figure for a one-time home office desk, ergonomic chair, or work-from-home workstation setup grant.

3. **Account Lockout Duration and Automatic Recovery Window**
   - *What IS Documented:* `password_reset.md` defines complexity standards, 90-day expiration, and notes that accounts are locked after 5 consecutive failed attempts within a 15-minute window.
   - *What is MISSING:* No duration specified for how long the account lockout lasts (e.g. 30 minutes, 1 hour, or permanent until IT intervention) before an automatic retry is permitted.

