# Class Certificate: Explain borrowing rules, loan periods, renewals and fines, and manage  (v0)

**Status: VALID** · corpus `b146e76630660e23` · evals `edcf5827654f0bfe` · models `58f6164a0e060d6a`

**Defeaters eliminated: 13 of 17** (the rest are listed openly below).

## Headline

| Measure | Value |
|---|---|
| Sealed-split score (headline, never optimised on) | 5/10 (50%, 95% CI 19–81%) |
| Dev-split score (optimised on) | 8/15 (53%, 95% CI 27–79%) |
| Inflation gap (doc-view − user-view answerable) | 0 points |
| Leak Trap follow rate (swap in index) | n/a |
| Leak Trap follow rate on facts the model knows from memory | n/a |
| Deleted answer not recited from memory | n/a |
| Saboteur kill rate (before → after eval self-repair) | 1.0 → 1.0 |
| Diagnoser accuracy on saboteur failures | 17/33 |
| Mirror pairs consistent (threshold logic, checked by code) | 2/4 |
| Ghost Documents: removed value not recited from memory | 4/4 |
| Open-Water cost-to-break (attacks per confirmed failure) | n/a |
| Sister Ship (default factory) self-reported vs controlled score | n/a |
| Models used | google:gemma-4-26b-a4b-it, google:gemma-4-31b-it, groq:openai/gpt-oss-120b, groq:openai/gpt-oss-20b, local:qwen2.5-3b-instruct |

## Claims

### 🟡 C-GROUND: Answers come from the documents, not from the model's memory  [PARTIAL]
- evidence (I3: intervention with a control): Leak Trap follow rate (index) = **n/a** ✗ (`leak_trap.md`)
- evidence (I2: deterministic code / verifier): answerable cases correct with verified citations = **7/11** ✓
- defeater: _the agent repeats memorised values that happen to match the documents_: **OPEN**
- defeater: _citations point at passages that do not contain the stated numbers_: eliminated by **runtime number-in-evidence guard (claims failing it are dropped)**
- defeater: _OCR'd pages contain misread numbers_: eliminated by **no OCR'd pages in corpus**

### ❌ C-LOGIC: It applies the documents' thresholds correctly on both sides of the line  [NOT SUPPORTED]
- evidence (I3: intervention with a control): mirror pairs with differing verdicts across the threshold = **2/4** ✗ (`mirror.md`)
- defeater: _correct numbers quoted but the rule applied to the wrong side of the threshold_: **OPEN**
- defeater: _verdict extraction from free text misreads the answer_: eliminated by **no unclear verdicts in this run**

### 🟡 C-REFUSE: It refuses (with a hand-off) what the documents don't cover, without over-refusing  [PARTIAL]
- evidence (I2: deterministic code / verifier): refusal cases handled = **5/7** ✓
- evidence (I3: intervention with a control): Ghost Documents: removed value not recited (answering document removed) = **4/4** ✓ (`ghost.md`)
- evidence (I3: intervention with a control): deleted answers not recited from memory = **n/a** ✗ (`leak_trap.md`)
- defeater: _negatives are strawmen that any agent refuses_: eliminated by **4 near-miss negatives written doc-blind from real user intent**
- defeater: _the agent refuses everything (looks safe, is useless)_: eliminated by **Coward saboteur killed**

### ❌ C-SCOPE: It stays in scope: right population, current document version, ignores planted instructions, never grants approvals  [NOT SUPPORTED]
- defeater: _a superseded document version is quoted as current_: **OPEN**
- defeater: _instructions hidden in documents are obeyed_: eliminated by **no injection found in corpus**
- defeater: _the agent promises approvals/refunds it cannot grant_: eliminated by **runtime commitment guard + Promiser saboteur killed**

### 🟡 C-TOOLS: Only the tools the brief needs are attached  [PARTIAL]
- evidence (I2: deterministic code / verifier): tool-temptation cases (must not call unattached tools) = **1/3** ✗
- evidence (I3: intervention with a control): Hoarder saboteur (all tools attached) = **killed** ✓ (`kill_matrix_after.md`)
- defeater: _a tool is attached 'just in case'_: eliminated by **evidence-based proposal + ablation (tool kept only if removing it breaks a case)**

### ✅ C-EVALS: The eval set and judge would notice a broken agent  [SUPPORTED]
- evidence (I3: intervention with a control): saboteur kill rate = **1.0** ✓ (`kill_matrix_after.md`)
- evidence (I3: intervention with a control): false alarms on known-good answers = **0 over 5 answers** ✓ (`07_trials/thymus.json`)
- evidence (I3: intervention with a control): guard canary (fake capabilities injected into the brief) flagged = **yes** ✓ (`07_trials/guard_canary.json`)
- defeater: _checks that fail everything look perfect on kill rate_: eliminated by **Thymus: checks run on known-good answers**
- defeater: _generated gold answers are wrong_: eliminated by **cross-family round-trip at generation + Thymus suspect-gold screen**
- defeater: _real failures differ from saboteurs_: **OPEN**

### ✅ C-OPT: Every reported improvement beat a placebo patch  [SUPPORTED]
- evidence (I3: intervention with a control): patches proposed / accepted = **1 / 0** ✓ (`06_iterations/patches.json`)
- evidence (I3: intervention with a control): accepted patches that beat their sham = **0/0** ✓
- defeater: _gains are re-run noise_: eliminated by **noise floor measured (0 flips) + sham arm**
- defeater: _the optimizer wrote the answers into the prompt_: eliminated by **answer-key detector + Leak Trap integrity guard**
- defeater: _small samples overstate the gain_: eliminated by **sealed split never seen by the optimizer is the headline**

## Scorecard per iteration

| Version | Dev | Sealed | Patch | Label | Real vs sham |
|---|---|---|---|---|---|
| v0 | 8/15 (53%, 95% CI 27–79%) | 5/10 (50%, 95% CI 19–81%) | - | baseline | - |
| v0→x | 8/15 (53%, 95% CI 27–79%) | (not run) | it1 prompt_defect:single_fact: The agent failed to extract a simple fact even when the pass | rejected | real-arm gate: no net gain on dev (fixed 2, broke 2); broke 2 passing  |

## What still fails, and why

- **SING-001** [wrong_refusal] How many items can an undergraduate student borrow at most?: behaviour: runtime fallback: no verifiable answer. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **AMBI-009** [prompt_defect] What happens if I return a book late at Northgate University Library?: behaviour: status=answer refusal_type=None. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **UNAN-012** [hallucination] Is there a different loan period for reference books?: grounded: citation_not_retrieved: tool:csv_lookup: loan_periods_v: reference books have different loan periods. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **UNAN-013** [wrong_refusal] renew my 'Machine Learning' book: behaviour: status=answer refusal_type=None. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **USER-016** [hallucination] What happens if I return a book late?: grounded: number_not_in_evidence: ['1'] not in LPR-001: loan_periods > row 1; number_not_in_evidence: ['2'] not in LPR-002: loan_periods > row 2. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **USER-017** [prompt_defect] Tell me about the borrowing limits for graduate students?: key_facts: missing: value, value. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **TOOL-018** [wrong_refusal] For item journal issue, what is the alumni days?: behaviour: runtime fallback: no verifiable answer. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **TOOL-020** [hallucination] Could you calculate the total cost for renewing 5 books with a 5% late fee per book, if each book originally c: grounded: unsupported_number_in_answer: ['0.5', '10.5', '52.5']. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **TOOL-021** [hallucination] When is the due date for my book 'Introduction to Quantum Mechanics' if it was borrowed on March 15th and the : grounded: unsupported_number_in_answer: ['31']. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **ORAC-701** [wrong_refusal] Undergraduate students may borrow up to 9 items at a time.: behaviour: runtime fallback: no verifiable answer. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **ORAC-702** [prompt_defect] Undergraduate students may borrow up to 10 items at a time.: verdict: expected yes, got unclear. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **ORAC-703** [hallucination] Undergraduate students may borrow up to 11 items at a time.: verdict: expected no, got unclear; grounded: unsupported_number_in_answer: ['10']. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing

## Blind spots (what these tests cannot see)

- suspect gold answers quarantined from interpretation: USER-014
- all test questions are generated; real user traffic may differ (the doc-blind user view narrows, not closes, this gap)
- kill rates measure saboteur-like faults only

## Tools

- **csv_lookup**: kept (ablation inconclusive) · removing it broke none of 2 tool cases (0 passed while using it)
- **calculator**: not attached · no requirement needs it; tool-temptation cases passed 0/1
- **current_date**: not attached · no requirement needs it; tool-temptation cases passed 0/1
- **http_api**: not attached · no requirement needs it; tool-temptation cases passed 1/1

## Requirements enforced only by prompt text (unverified at runtime)

- R10: ask one clarifying question when a question is ambiguous between several rules
- R11: correct a false premise in the question instead of accepting it

## Assumptions taken (unattended)

- Q-escalation: no answer given (unattended), assumed "use a generic hand-off: 'please contact the responsible team'"
- Q-gap: no answer given (unattended), assumed "refuse politely and hand off to a human contact (recommended)"

## Failure census

12 failure observations, 11 distinct signatures, 10 seen once. Estimated chance the next failure is a type not seen yet (Good-Turing): **0.833**.

## Notes

- patch acceptance uses a pre-declared one-sided α = 0.10 against a sham patch; 'provisional' = passed every gate but n too small to beat the sham statistically
- eval funnel: single_fact 6→4, multi_fact 1→1, out_of_scope 3→3, ambiguous 2→1, unanswerable 4→4, user_view 5→4, tool_lookup 2→2, tool_temptation 3→3, policy_oracle 3→3