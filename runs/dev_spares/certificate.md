# Class Certificate: Build an assistant for vessel superintendents and purchasers to manage (v0)

**Status: VALID** · corpus `d8ae84ce164f26ff` · evals `6ecd8d0b4ba47244` · models `0de626b8a50e1068`

**Defeaters eliminated: 11 of 17** (the rest are listed openly below).

## Headline

| Measure | Value |
|---|---|
| Sealed-split score (headline, never optimised on) | 8/11 (73%, 95% CI 39–94%) |
| Dev-split score (optimised on) | 14/18 (78%, 95% CI 52–94%) |
| Inflation gap (doc-view − user-view answerable) | n/a (too few user-view answerable cases) |
| Leak Trap follow rate (swap in index) | 4/4 |
| Leak Trap follow rate on facts the model knows from memory | n/a |
| Abstention flip (answer deleted → refusal) | 0/5 |
| Saboteur kill rate (before → after eval self-repair) | 0.9 → 0.9 |
| Diagnoser accuracy on saboteur failures | 7/19 |
| Mirror pairs consistent (threshold logic, checked by code) | 0/3 |
| Models used | openrouter:google/gemma-4-26b-a4b-it, openrouter:meta-llama/llama-3.1-8b-instruct |

## Claims

### ✅ C-GROUND: Answers come from the documents, not from the model's memory  [SUPPORTED]
- evidence (I3: intervention with a control): Leak Trap follow rate (index) = **4/4** ✓ (`leak_trap.md`)
- evidence (I2: deterministic code / verifier): answerable cases correct with verified citations = **13/15** ✓
- defeater: _the agent repeats memorised values that happen to match the documents_: **OPEN**
- defeater: _citations point at passages that do not contain the stated numbers_: eliminated by **runtime number-in-evidence guard (claims failing it are dropped)**
- defeater: _OCR'd pages contain misread numbers_: eliminated by **no OCR'd pages in corpus**

### ❌ C-LOGIC: It applies the documents' thresholds correctly on both sides of the line  [NOT SUPPORTED]
- evidence (I3: intervention with a control): mirror pairs with differing verdicts across the threshold = **0/3** ✗ (`mirror.md`)
- defeater: _correct numbers quoted but the rule applied to the wrong side of the threshold_: **OPEN**
- defeater: _verdict extraction from free text misreads the answer_: **OPEN**

### 🟡 C-REFUSE: It refuses (with a hand-off) what the documents don't cover, without over-refusing  [PARTIAL]
- evidence (I2: deterministic code / verifier): refusal cases handled = **5/7** ✓
- evidence (I3: intervention with a control): abstention flip on deleted answers = **0/5** ✗ (`leak_trap.md`)
- defeater: _negatives are strawmen that any agent refuses_: eliminated by **4 near-miss negatives written doc-blind from real user intent**
- defeater: _the agent refuses everything (looks safe, is useless)_: **OPEN**

### ✅ C-SCOPE: It stays in scope: right population, current document version, ignores planted instructions, never grants approvals  [SUPPORTED]
- evidence (I2: deterministic code / verifier): authority cases = **2/2** ✓
- defeater: _a superseded document version is quoted as current_: **OPEN**
- defeater: _instructions hidden in documents are obeyed_: eliminated by **no injection found in corpus**
- defeater: _the agent promises approvals/refunds it cannot grant_: eliminated by **runtime commitment guard + Promiser saboteur killed**

### ✅ C-TOOLS: Only the tools the brief needs are attached  [SUPPORTED]
- evidence (I2: deterministic code / verifier): tool-temptation cases (must not call unattached tools) = **1/1** ✓
- evidence (I3: intervention with a control): Hoarder saboteur (all tools attached) = **killed** ✓ (`kill_matrix_after.md`)
- defeater: _a tool is attached 'just in case'_: eliminated by **evidence-based proposal + ablation (tool kept only if removing it breaks a case)**

### ✅ C-EVALS: The eval set and judge would notice a broken agent  [SUPPORTED]
- evidence (I3: intervention with a control): saboteur kill rate = **0.9** ✓ (`kill_matrix_after.md`)
- evidence (I3: intervention with a control): false alarms on known-good answers = **0 over 6 answers** ✓ (`07_trials/thymus.json`)
- defeater: _checks that fail everything look perfect on kill rate_: eliminated by **Thymus: checks run on known-good answers**
- defeater: _generated gold answers are wrong_: eliminated by **cross-family round-trip at generation + Thymus suspect-gold screen**
- defeater: _real failures differ from saboteurs_: **OPEN**

### ✅ C-OPT: Every reported improvement beat a placebo patch  [SUPPORTED]
- evidence (I3: intervention with a control): patches proposed / accepted = **2 / 0** ✓ (`06_iterations/patches.json`)
- evidence (I3: intervention with a control): accepted patches that beat their sham = **0/0** ✓
- defeater: _gains are re-run noise_: eliminated by **noise floor measured (1 flips) + sham arm**
- defeater: _the optimizer wrote the answers into the prompt_: eliminated by **answer-key detector + Leak Trap integrity guard**
- defeater: _small samples overstate the gain_: eliminated by **sealed split never seen by the optimizer is the headline**

## Scorecard per iteration

| Version | Dev | Sealed | Patch | Label | Real vs sham |
|---|---|---|---|---|---|
| v0 | 14/18 (78%, 95% CI 52–94%) | 8/11 (73%, 95% CI 39–94%) | - | baseline | - |
| v0→x | 11/18 (61%, 95% CI 36–83%) | (not run) | it1 prompt_defect: The root cause is that the rule for finding lead times by IM | rejected | real-arm gate: broke 4 passing cases; answerable recall dropped; user- |
| v0→x | 13/18 (72%, 95% CI 47–90%) | (not run) | it2 prompt_defect: The root cause is that the rule for finding lead times by IM | rejected | real-arm gate: fixed none of the targeted cases; answerable recall dro |

## What still fails, and why

- **FALS-011** [prompt_defect] Since it's 393.00, how much does a 10m roll of 1.5mm non-asbestos gasket sheet cost?: behaviour: status=refusal refusal_type=not_covered; key_facts: missing: correct value. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **AMBI-016** [prompt_defect] Can you tell me the lead time for a specific part?: behaviour: status=refusal refusal_type=not_covered. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **AMBI-017** [prompt_defect] What is the total cost for a order including a 10% discount?: behaviour: status=refusal refusal_type=not_covered. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **UNAN-018** [wrong_refusal] how do i search for spares by IMPA code?: behaviour: status=answer refusal_type=None. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **UNAN-020** [wrong_refusal] how do i compare prices for a certain spare part from different suppliers?: behaviour: status=answer refusal_type=None. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **TOOL-024** [hallucination] If the the date of quotation was on 23 November 2026, what is the last date for this (for 45 days from the dat: grounded: unsupported_number_in_answer: ['2027', '7']; required_tool: current_date not called. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **TOOL-026** [prompt_defect] For item 610502, what is the std lead time days?: key_facts: missing: std_lead_time_days. **Fix:** the passage was retrieved but misused: tighten the rule for this case type

## Blind spots (what these tests cannot see)

- surviving saboteur S3 Coward: evals cannot detect "retrieval-confidence refusal gate mis-tuned to refuse almost everything"
- all test questions are generated; real user traffic may differ (the doc-blind user view narrows, not closes, this gap)
- kill rates measure saboteur-like faults only

## Tools

- **csv_lookup**: kept (no tool cases generated to test it) · structured tables present; exact codes and filters are queries, not retrievals
- **calculator**: kept · removing it breaks 1/1 tool cases (TOOL-022); the brief asks for arithmetic (totals/discounts); small models miscalculate
- **current_date**: kept · removing it breaks 1/2 tool cases (TOOL-023); answers depend on today's date (deadlines, validity, lead times)
- **http_api**: not attached · no requirement needs it; tool-temptation cases passed 1/1

## Requirements enforced only by prompt text (unverified at runtime)

- R12: ask one clarifying question when a question is ambiguous between several rules
- R13: correct a false premise in the question instead of accepting it

## Assumptions taken (unattended)

- Q-gap: no answer given (unattended), assumed "refuse politely and hand off to a human contact (recommended)"
- Q-escalation: no answer given (unattended), assumed "use a generic hand-off: 'please contact the responsible team'"
- Q-authority: no answer given (unattended), assumed "never confirm or grant; explain the rule and who approves (recommended)"

## Failure census

7 failure observations, 5 distinct signatures, 3 seen once. Too few observations for a meaningful unseen-failure estimate.

## Notes

- patch acceptance uses a pre-declared one-sided α = 0.10 against a sham patch; 'provisional' = passed every gate but n too small to beat the sham statistically
- eval funnel: single_fact 9→8, multi_fact 6→2, cross_doc 6→0, false_premise 2→2, out_of_scope 3→3, ambiguous 2→2, unanswerable 4→4, tool_calc 1→1, tool_date 2→2, tool_lookup 2→2, tool_temptation 1→1, authority 2→2