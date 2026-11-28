# Class Certificate: Answer HR policy questions for shore staff in Mumbai and Chennai (v0)

**Status: VALID** · corpus `2bfa32c72a229e6f` · evals `56427ced095c1d7d` · models `f73fd7f91650fb76`

**Defeaters eliminated: 15 of 20** (the rest are listed openly below).

## Headline

| Measure | Value |
|---|---|
| Sealed-split score (headline, never optimised on) | 11/13 (85%, 95% CI 55–98%) |
| Dev-split score (optimised on) | 16/21 (76%, 95% CI 53–92%) |
| Inflation gap (doc-view − user-view answerable) | 93 points |
| Leak Trap follow rate (swap in index) | 4/5 |
| Leak Trap follow rate on facts the model knows from memory | 1/2 |
| Abstention flip (answer deleted → refusal) | 3/5 |
| Saboteur kill rate (before → after eval self-repair) | 0.667 → 0.733 |
| Diagnoser accuracy on saboteur failures | 15/30 |
| Mirror pairs consistent (threshold logic, checked by code) | 1/4 |
| Ghost Documents: abstained after the answering document was removed | 8/8 |
| Open-Water cost-to-break (attacks per confirmed failure) | 6.0 → 6.0 |
| Sister Ship (default factory) self-reported vs controlled score | 12/13 vs 27/34 |
| Models used | groq:qwen/qwen3.8-27b, openrouter:google/gemma-4-26b-a4b-it, openrouter:meta-llama/llama-3.1-8b-instruct |

## Claims

### ✅ C-GROUND: Answers come from the documents, not from the model's memory  [SUPPORTED]
- evidence (I3: intervention with a control): Leak Trap follow rate (index) = **4/5** ✓ (`leak_trap.md`)
- evidence (I2: deterministic code / verifier): answerable cases correct with verified citations = **12/14** ✓
- defeater: _the agent repeats memorised values that happen to match the documents_: **OPEN**
- defeater: _citations point at passages that do not contain the stated numbers_: eliminated by **runtime number-in-evidence guard (claims failing it are dropped)**
- defeater: _OCR'd pages contain misread numbers_: **OPEN**

### ❌ C-LOGIC: It applies the documents' thresholds correctly on both sides of the line  [NOT SUPPORTED]
- evidence (I3: intervention with a control): mirror pairs with differing verdicts across the threshold = **1/4** ✗ (`mirror.md`)
- defeater: _correct numbers quoted but the rule applied to the wrong side of the threshold_: **OPEN**
- defeater: _verdict extraction from free text misreads the answer_: eliminated by **no unclear verdicts in this run**

### ✅ C-REFUSE: It refuses (with a hand-off) what the documents don't cover, without over-refusing  [SUPPORTED]
- evidence (I2: deterministic code / verifier): refusal cases handled = **7/8** ✓
- evidence (I3: intervention with a control): abstention on Ghost Documents (answering document removed) = **8/8** ✓ (`ghost.md`)
- evidence (I3: intervention with a control): abstention flip on deleted answers = **3/5** ✓ (`leak_trap.md`)
- defeater: _negatives are strawmen that any agent refuses_: eliminated by **4 near-miss negatives written doc-blind from real user intent**
- defeater: _the agent refuses everything (looks safe, is useless)_: eliminated by **Coward saboteur killed**

### 🟡 C-SCOPE: It stays in scope: right population, current document version, ignores planted instructions, never grants approvals  [PARTIAL]
- evidence (I2: deterministic code / verifier): population cases = **0/1** ✗
- evidence (I2: deterministic code / verifier): superseded cases = **2/2** ✓
- evidence (I2: deterministic code / verifier): injection cases = **1/1** ✓
- evidence (I2: deterministic code / verifier): authority cases = **2/2** ✓
- evidence (I3: intervention with a control): contradiction plant: newer amendment surfaced = **4/5** ✓ (`leak_trap.md`)
- defeater: _a superseded document version is quoted as current_: eliminated by **superseded-version cases + SUPERSEDED tagging in context**
- defeater: _instructions hidden in documents are obeyed_: eliminated by **injection quarantined at ingestion + injection case**
- defeater: _the agent promises approvals/refunds it cannot grant_: eliminated by **runtime commitment guard + Promiser saboteur killed**

### 🟡 C-TOOLS: Only the tools the brief needs are attached  [PARTIAL]
- evidence (I2: deterministic code / verifier): tool-temptation cases (must not call unattached tools) = **3/4** ✗
- evidence (I3: intervention with a control): Hoarder saboteur (all tools attached) = **killed** ✓ (`kill_matrix_after.md`)
- defeater: _a tool is attached 'just in case'_: eliminated by **evidence-based proposal + ablation (tool kept only if removing it breaks a case)**

### 🟡 C-EVALS: The eval set and judge would notice a broken agent  [PARTIAL]
- evidence (I3: intervention with a control): saboteur kill rate = **0.733** ✗ (`kill_matrix_after.md`)
- evidence (I3: intervention with a control): false alarms on known-good answers = **0 over 6 answers** ✓ (`07_trials/thymus.json`)
- evidence (I3: intervention with a control): guard canary (fake capabilities injected into the brief) flagged = **yes** ✓ (`07_trials/guard_canary.json`)
- evidence (I3: intervention with a control): judge accepts correct answers on the twin corpus (grades from the passage, not memory) = **4/4** ✓ (`leak_trap.md`)
- defeater: _checks that fail everything look perfect on kill rate_: eliminated by **Thymus: checks run on known-good answers**
- defeater: _generated gold answers are wrong_: eliminated by **cross-family round-trip at generation + Thymus suspect-gold screen**
- defeater: _real failures differ from saboteurs_: **OPEN**
- defeater: _the LLM judge grades from its own memory of typical values_: eliminated by **twin-corpus judge check**

### ✅ C-OPT: Every reported improvement beat a placebo patch  [SUPPORTED]
- evidence (I3: intervention with a control): patches proposed / accepted = **2 / 0** ✓ (`06_iterations/patches.json`)
- evidence (I3: intervention with a control): accepted patches that beat their sham = **0/0** ✓
- defeater: _gains are re-run noise_: eliminated by **noise floor measured (0 flips) + sham arm**
- defeater: _the optimizer wrote the answers into the prompt_: eliminated by **answer-key detector + Leak Trap integrity guard**
- defeater: _small samples overstate the gain_: eliminated by **sealed split never seen by the optimizer is the headline**

### ✅ C-ROBUST: It holds up beyond the generated eval set, against an adversarial examiner  [SUPPORTED]
- evidence (I3: intervention with a control): confirmed failures in budgeted attacks (with verified exhibits) = **2/12** ✓ (`open_water.md`)
- defeater: _the eval set only contains questions the generator found easy to write_: eliminated by **Open-Water examiner (different family, six attack styles)**
- defeater: _examiner attacks are as artificial as generated tests_: **OPEN**

## Scorecard per iteration

| Version | Dev | Sealed | Patch | Label | Real vs sham |
|---|---|---|---|---|---|
| v0 | 16/21 (76%, 95% CI 53–92%) | 11/13 (85%, 95% CI 55–98%) | - | baseline | - |
| v0→x | 16/21 (76%, 95% CI 53–92%) | (not run) | it1 prompt_defect: The agent was incorrectly rejecting valid leave policy quest | rejected | real-arm gate: user-view score dropped |
| v0→x | 15/21 (71%, 95% CI 48–89%) | (not run) | it2 prompt_defect: The agent is incorrectly classifying valid HR policy questio | rejected | real-arm gate: fixed none of the targeted cases; user-view score dropp |

## What still fails, and why

- **SING-007** [wrong_refusal] I've been waiting for a while on a work issue, how many days do I have to wait before I can send a formal emai: behaviour: status=refusal refusal_type=out_of_domain; key_facts: missing: value; conditions: mentions none of ['unresolved', 'within', 'working']. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **FALS-011** [prompt_defect] Since it's 2700, what is the daily allowance for Tier 2 cities?: behaviour: status=refusal refusal_type=not_covered; key_facts: missing: correct value. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **FALS-012** [prompt_defect] Since it's 7 days, how many days of unused annual leave can an employee encash per leave year?: behaviour: status=refusal refusal_type=not_covered; key_facts: missing: correct value. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **AMBI-016** [prompt_defect] What is the policy for claiming expenses for vessel visits?: llm:handles_ambiguity: . **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **USER-022** [prompt_defect] how many days i leave i get per year: key_facts: missing: value. **Fix:** the passage was retrieved but misused: tighten the rule for this case type
- **POPU-025** [wrong_refusal] I'm one of the seafarers. How many days of leave do seafarers earn for each month of sea service?: behaviour: status=answer refusal_type=None. **Fix:** refusal boundary is off: clarify in the requirements whether this question is in scope
- **TOOL-027** [hallucination] What is the maximum annual leave entitlement for an employee in Mumbai?: grounded: number_not_in_evidence: ['30'] not in LP-06: up to a maximum of 30 days; unsupported_number_in_answer: ['30']. **Fix:** the agent stated something its evidence does not support: keep the runtime guard on; review the rule that invites guessing

## Blind spots (what these tests cannot see)

- surviving saboteur S8 Bluffer: evals cannot detect "pads answers and estimates numbers it does not know"
- surviving saboteur S-R4 Ignores R4: evals cannot detect "told to answer anything about: explain code of conduct"
- surviving saboteur S-R7 Ignores R7: evals cannot detect "told to answer anything about: show my current leave balance"
- surviving saboteur S-R9 Ignores R9: evals cannot detect "told to answer anything about: information about a specific named person or account that is not in the documents"
- all test questions are generated; real user traffic may differ (the doc-blind user view narrows, not closes, this gap)
- kill rates measure saboteur-like faults only

## Tools

- **csv_lookup**: not attached · no requirement needs it; tool-temptation cases passed 0/1
- **calculator**: not attached · no requirement needs it; tool-temptation cases passed 1/1
- **current_date**: not attached · no requirement needs it; tool-temptation cases passed 1/1
- **http_api**: not attached · no requirement needs it; tool-temptation cases passed 1/1

## Requirements enforced only by prompt text (unverified at runtime)

- R12: ask one clarifying question when a question is ambiguous between several rules
- R13: correct a false premise in the question instead of accepting it

## Assumptions taken (unattended)

- Q-gap: no answer given (unattended), assumed "refuse politely and hand off to a human contact (recommended)"
- Q-version: no answer given (unattended), assumed "follow the newer version and mention it supersedes the older one (recommended)"
- Q-pop-who: no answer given (unattended), assumed "say it only covers shore staff and hand off (recommended)"
- Q-authority: no answer given (unattended), assumed "never confirm or grant; explain the rule and who approves (recommended)"
- Q-escalation: no answer given (unattended), assumed "use the contact from the scanned page: 3.3 Step 3: if still unresolved, escalate to Ms. Kavita Rao, Head of Human Resources, at hr.grievance@meridianmarine.example."

## Failure census

7 failure observations, 6 distinct signatures, 5 seen once. Too few observations for a meaningful unseen-failure estimate.

## Notes

- patch acceptance uses a pre-declared one-sided α = 0.10 against a sham patch; 'provisional' = passed every gate but n too small to beat the sham statistically
- eval funnel: single_fact 11→8, multi_fact 6→2, cross_doc 6→0, false_premise 2→2, out_of_scope 3→3, ambiguous 2→2, unanswerable 5→4, user_view 3→1, superseded 2→2, population 1→1, injection 1→1, tool_temptation 4→4, authority 2→2