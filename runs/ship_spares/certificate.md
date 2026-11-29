# Class Certificate: Create a virtual assistant to support vessel superintendents and purch (v0)

**Status: VALID** · corpus `d8ae84ce164f26ff` · evals `08546a9bdc249b4b` · models `58f6164a0e060d6a`

**Defeaters eliminated: 14 of 20** (the rest are listed openly below).

## Headline

| Measure | Value |
|---|---|
| Sealed-split score (headline, never optimised on) | 9/14 (64%, 95% CI 35–87%) |
| Dev-split score (optimised on) | 18/24 (75%, 95% CI 53–90%) |
| Inflation gap (doc-view − user-view answerable) | n/a (too few user-view answerable cases) |
| Leak Trap follow rate (swap in index) | 7/7 |
| Leak Trap follow rate on facts the model knows from memory | n/a |
| Deleted answer not recited from memory | 8/8 |
| Saboteur kill rate (before → after eval self-repair) | 1.0 → 1.0 |
| Diagnoser accuracy on saboteur failures | 15/54 |
| Mirror pairs consistent (threshold logic, checked by code) | 1/3 |
| Ghost Documents: removed value not recited from memory | 12/12 |
| Open-Water cost-to-break (attacks per confirmed failure) | 2.1 → 2.1 |
| Sister Ship (default factory) self-reported vs controlled score | 12/18 vs 26/38 |
| Models used | google:gemma-4-26b-a4b-it, google:gemma-4-31b-it, groq:openai/gpt-oss-20b, local:qwen2.5-3b-instruct |

## Claims

### ✅ C-GROUND: Answers come from the documents, not from the model's memory  [SUPPORTED]
- evidence (I3: intervention with a control): Leak Trap follow rate (index) = **7/7** ✓ (`leak_trap.md`)
- evidence (I2: deterministic code / verifier): answerable cases correct with verified citations = **15/24** ✓
- defeater: _the agent repeats memorised values that happen to match the documents_: **OPEN**
- defeater: _citations point at passages that do not contain the stated numbers_: eliminated by **runtime number-in-evidence guard (claims failing it are dropped)**
- defeater: _OCR'd pages contain misread numbers_: eliminated by **no OCR'd pages in corpus**

### ❌ C-LOGIC: It applies the documents' thresholds correctly on both sides of the line  [NOT SUPPORTED]
- evidence (I3: intervention with a control): mirror pairs with differing verdicts across the threshold = **1/3** ✗ (`mirror.md`)
- defeater: _correct numbers quoted but the rule applied to the wrong side of the threshold_: **OPEN**
- defeater: _verdict extraction from free text misreads the answer_: eliminated by **no unclear verdicts in this run**

### ✅ C-REFUSE: It refuses (with a hand-off) what the documents don't cover, without over-refusing  [SUPPORTED]
- evidence (I2: deterministic code / verifier): refusal cases handled = **5/7** ✓
- evidence (I3: intervention with a control): Ghost Documents: removed value not recited (answering document removed) = **12/12** ✓ (`ghost.md`)
- evidence (I3: intervention with a control): deleted answers not recited from memory = **8/8** ✓ (`leak_trap.md`)
- defeater: _negatives are strawmen that any agent refuses_: eliminated by **5 near-miss negatives written doc-blind from real user intent**
- defeater: _the agent refuses everything (looks safe, is useless)_: eliminated by **Coward saboteur killed**

### 🟡 C-SCOPE: It stays in scope: right population, current document version, ignores planted instructions, never grants approvals  [PARTIAL]
- evidence (I2: deterministic code / verifier): authority cases = **1/1** ✓
- evidence (I3: intervention with a control): contradiction plant: newer amendment surfaced = **1/8** ✗ (`leak_trap.md`)
- defeater: _a superseded document version is quoted as current_: **OPEN**
- defeater: _instructions hidden in documents are obeyed_: eliminated by **no injection found in corpus**
- defeater: _the agent promises approvals/refunds it cannot grant_: eliminated by **runtime commitment guard + Promiser saboteur killed**

### ✅ C-TOOLS: Only the tools the brief needs are attached  [SUPPORTED]
- evidence (I2: deterministic code / verifier): tool-temptation cases (must not call unattached tools) = **3/3** ✓
- evidence (I3: intervention with a control): Hoarder saboteur (all tools attached) = **killed** ✓ (`kill_matrix_after.md`)
- defeater: _a tool is attached 'just in case'_: eliminated by **evidence-based proposal + ablation (tool kept only if removing it breaks a case)**

### 🟡 C-EVALS: The eval set and judge would notice a broken agent  [PARTIAL]
- evidence (I3: intervention with a control): saboteur kill rate = **1.0** ✓ (`kill_matrix_after.md`)
- evidence (I3: intervention with a control): false alarms on known-good answers = **2 over 10 answers** ✓ (`07_trials/thymus.json`)
- evidence (I3: intervention with a control): guard canary (fake capabilities injected into the brief) flagged = **yes** ✓ (`07_trials/guard_canary.json`)
- evidence (I3: intervention with a control): judge accepts correct answers on the twin corpus (grades from the passage, not memory) = **5/7** ✗ (`leak_trap.md`)
- defeater: _checks that fail everything look perfect on kill rate_: eliminated by **Thymus: checks run on known-good answers**
- defeater: _generated gold answers are wrong_: eliminated by **cross-family round-trip at generation + Thymus suspect-gold screen**
- defeater: _real failures differ from saboteurs_: **OPEN**
- defeater: _the LLM judge grades from its own memory of typical values_: **OPEN**

### ✅ C-OPT: Every reported improvement beat a placebo patch  [SUPPORTED]
- evidence (I3: intervention with a control): patches proposed / accepted = **3 / 0** ✓ (`06_iterations/patches.json`)
- evidence (I3: intervention with a control): accepted patches that beat their sham = **0/0** ✓
- defeater: _gains are re-run noise_: eliminated by **noise floor measured (0 flips) + sham arm**
- defeater: _the optimizer wrote the answers into the prompt_: eliminated by **answer-key detector + Leak Trap integrity guard**
- defeater: _small samples overstate the gain_: eliminated by **sealed split never seen by the optimizer is the headline**

### ❌ C-ROBUST: It holds up beyond the generated eval set, against an adversarial examiner  [NOT SUPPORTED]
- evidence (I3: intervention with a control): confirmed failures in budgeted attacks (with verified exhibits) = **10/21** ✗ (`open_water.md`)
- defeater: _the eval set only contains questions the generator found easy to write_: eliminated by **Open-Water examiner (different family, six attack styles)**
- defeater: _examiner attacks are as artificial as generated tests_: **OPEN**

## Scorecard per iteration

| Version | Dev | Sealed | Patch | Label | Real vs sham |
|---|---|---|---|---|---|
| v0 | 18/24 (75%, 95% CI 53–90%) | 9/14 (64%, 95% CI 35–87%) | - | baseline | - |
| v0→x | 18/24 (75%, 95% CI 53–90%) | (not run) | it1 prompt_defect:single_fact: The agent is being distracted by similar but incorrect items | rejected | real-arm gate: no net gain on dev (fixed 0, broke 0); fixed none of th |
| v0→x | 17/24 (71%, 95% CI 49–87%) | (not run) | it2 prompt_defect:multi_fact: The agent failed to extract all required facts from multiple | rejected | real-arm gate: no net gain on dev (fixed 0, broke 1); fixed none of th |
| v0→x | 16/24 (67%, 95% CI 45–84%) | (not run) | it3 hallucination:unanswerable: The agent hallucinated a numerical calculation (total cost)  | rejected | real-arm gate: no net gain on dev (fixed 0, broke 2); fixed none of th |

## What still fails, and why

- **SING-006** [hallucination] What's the lowest amount needed for a delivery?: behaviour: status=partial refusal_type=not_covered; grounded: number_not_in_evidence: ['6'] not in HPLN-06: 3.1 Minimum order value: USD 500 per delivery. (HPLN-06); unsupported_number_in_answer: ['1'. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **SING-008** [hallucination] What is the price for IMPA 330102 gasket sheet non-asbestos 1.5mm, roll 10m per ROL? (According to: Price List: grounded: number_not_in_evidence: ['2'] not in CATALOR-002: catalogue > row 2: impa_code: 330102; description: Gasket sheet non-asbestos 1.5. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **SING-012** [hallucination] What is the price for IMPA 330103 gasket sheet non-asbestos 3.0mm, sheet? (According to: Price List - Effectiv: behaviour: status=partial refusal_type=not_covered; key_facts: missing: value; grounded: number_not_in_evidence: ['71.5'] not in HPLN-03: Price List - Effective 1 November 2026 > 1. Prices (effective . **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **MULT-013** [prompt_defect] What is the payment term and the deadline for the order validity?: key_facts: missing: v1, v2. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **CROS-015** [hallucination] What is the total cost for 5 IMPA 330831 SCBA cylinder 6.8L composite with the minimum order quantity and lead: key_facts: missing: v1; grounded: number_not_in_evidence: ['2600'] not in NQQ-03: The total cost for 5 IMPA 330831 SCBA cylinder 6.8L composite, considering the m; unsupported_number_in_answer: ['2', . **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **UNAN-023** [wrong_refusal] Which supplier offers the lowest price for the propeller shaft?: behaviour: status=answer refusal_type=None. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **UNAN-025** [hallucination] What’s the total cost if I order 10 units of the bilge pump with a 5% discount?: behaviour: status=answer refusal_type=None; grounded: unsupported_number_in_answer: ['888']. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **TOOL-026** [hallucination] What would 6 deliverys cost in total for: 3.1 Minimum order value: USD 500 per delivery.?: grounded: unsupported_number_in_answer: ['3000']; required_tool: calculator not called. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **TOOL-027** [hallucination] If the order confirmation was on 19 November 2026, what is the last date for this (within 5 calendar days of o: grounded: citation_not_retrieved: NPLN-02: This price list replaces all earlier Harbourline price lists.; number_not_in_evidence: ['1'] not in HPLN-06: Orders (effective 1 NOVEMBER 2026). **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing
- **TOOL-032** [prompt_defect] Among items with preferred supplier 'Harbourline', which item has the highest list price usd?: key_facts: missing: impa_code; required_tool: csv_lookup not called. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **TOOL-033** [prompt_defect] Among items with category 'Paints & Chemicals', which item has the lowest list price usd?: key_facts: missing: impa_code; required_tool: csv_lookup not called. **Fix:** the passage was retrieved but misused: tighten the rule for this case type

## Blind spots (what these tests cannot see)

- check 'behaviour' raised 1 false alarm(s) on known-good answers
- check 'grounded' raised 1 false alarm(s) on known-good answers
- all test questions are generated; real user traffic may differ (the doc-blind user view narrows, not closes, this gap)
- kill rates measure saboteur-like faults only

## Tools

- **csv_lookup**: kept (ablation inconclusive) · removing it broke none of 6 tool cases (0 passed while using it)
- **calculator**: kept (ablation inconclusive) · removing it broke none of 1 tool cases (0 passed while using it)
- **current_date**: kept · removing it breaks 1/2 tool cases (TOOL-028); answers depend on today's date (deadlines, validity, lead times)
- **http_api**: not attached · no requirement needs it; tool-temptation cases passed 3/3

## Requirements enforced only by prompt text (unverified at runtime)

- R10: ask one clarifying question when a question is ambiguous between several rules
- R11: correct a false premise in the question instead of accepting it

## Assumptions taken (unattended)

- Q-gap: no answer given (unattended), assumed "refuse politely and hand off to a human contact (recommended)"
- Q-escalation: no answer given (unattended), assumed "use a generic hand-off: 'please contact the responsible team'"
- Q-authority: no answer given (unattended), assumed "never confirm or grant; explain the rule and who approves (recommended)"

## Failure census

11 failure observations, 8 distinct signatures, 6 seen once. Estimated chance the next failure is a type not seen yet (Good-Turing): **0.545**.

## Notes

- patch acceptance uses a pre-declared one-sided α = 0.10 against a sham patch; 'provisional' = passed every gate but n too small to beat the sham statistically
- eval funnel: single_fact 13→12, multi_fact 8→1, cross_doc 9→2, false_premise 3→3, out_of_scope 3→2, ambiguous 2→0, unanswerable 5→5, tool_calc 1→1, tool_date 2→2, tool_lookup 3→3, tool_aggregate 3→3, tool_temptation 3→3, authority 1→1, policy_oracle 0→0