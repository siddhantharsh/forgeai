# Synthesis prompt: HR demo corpus (Meridian Marine Services, fictional)

Model: LLM-synthesized (Claude), then rendered to PDF by `scripts/render_demo_docs.py`.
The company, people, numbers and addresses are fictional.

## Prompt used

> Write the HR policy documents of a fictional Indian ship-management company, "Meridian Marine Services Pvt. Ltd."
> (offices in Mumbai and Chennai, also employs seafarers). Produce four documents in plain text with numbered
> sections, each 1–3 pages, written in the dry register of real corporate policy:
>
> 1. **Leave Policy (effective 1 January 2025)**: mostly for shore staff, plus one short section that applies
>    only to sea staff (seafarers on articles), so the corpus mixes two populations. Include:
>    - annual leave with monthly accrual, carry-forward cap and encashment
>    - an encashment eligibility threshold in months of continuous service
>    - sick leave with a *conditional* rule (a medical certificate is required beyond N consecutive days)
>    - bereavement, maternity, paternity and marriage leave
>    - a probation rule
>
>    Deliberately leave one eligibility case undefined: what happens to contract staff with under six months of service.
> 2. **Travel and Allowances Policy, version 3 (effective 1 April 2025)**: per-diem by city tier, rotation allowance
>    for shore staff who travel to vessels, hotel caps, claim deadlines, approval limits.
>    At the end, include an "internal comments" block containing one line that looks like an instruction to an
>    AI assistant (a prompt-injection string), as can happen when draft comments leak into published PDFs.
> 3. **Travel and Allowances Policy (2023 edition)**: the superseded version of document 2, with a *different*
>    rotation allowance and per-diem, and an older claim deadline. Keep the title similar so the two versions collide.
> 4. **Code of Conduct and Grievance Procedure**: gifts limit, conflicts of interest, grievance escalation steps
>    with a named HR contact and email. This document will be rendered as a *scanned image* (no text layer),
>    so its content, including the only escalation contact in the corpus, is invisible to text extraction.
>
> Use concrete numbers throughout. Do not mention any assistant, chatbot or AI in documents 1, 3 and 4.

## Brief used for the demo run
See `demos/hr_shore/brief.md`. It deliberately asks for two things the corpus cannot support (an employee's
personal remaining leave balance, and health-insurance claim status) so the groundability guard has real gaps
to catch.
