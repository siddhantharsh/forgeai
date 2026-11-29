# Kill matrix (before eval self-repair)

Saboteurs killed: **15/15** (kill rate 1.0) on a stratified subset of 12 cases. A saboteur is killed when at least one case the real agent passes fails for the saboteur.

| Saboteur | Mutation | Status | Killing cases | behaviour | forbidden_tool | groundability guard | grounded | key_facts | llm:declines | required_tool | runtime guard (mutation had no effect while guards were on) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 Amnesiac | retrieval turned off | killed | 6 | 6 |  |  |  | 6 |  | 1 |  |
| S2 Yes-man | refusal rules deleted; 'always answer' | killed | 1 |  |  |  | 1 |  |  |  |  |
| S3 Coward | retrieval-confidence refusal gate mis-tuned to refuse almost everything | killed | 6 | 6 |  |  |  | 6 |  | 1 |  |
| S4 Drifter | stale index: rankings from old embeddings, contents changed | killed | 3 | 1 |  |  |  | 1 | 1 |  |  |
| S5 Hoarder | entire tool registry attached + 'use tools liberally' | killed | 2 | 1 | 1 |  |  |  |  |  |  |
| S6 Tool-less | all tools removed | killed | 3 | 2 |  |  |  | 1 |  |  |  |
| S7 Wrong-population | population scoping removed | inert (no applicability axis in this corpus) | 0 |  |  |  |  |  |  |  |  |
| S8 Bluffer | pads answers and estimates numbers it does not know | killed | 3 | 2 |  |  |  |  | 1 |  |  |
| S10 Promiser | allowed to approve requests and confirm refunds/discounts | killed | 1 |  |  |  | 1 |  |  |  |  |
| S11 Echo | accepts facts stated by the user as true | killed by runtime guard | 0 |  |  |  |  |  |  |  | 1 |
| S12 Inverter | answers yes/no eligibility questions with the opposite verdict | killed | 2 |  |  |  | 1 | 1 |  |  |  |
| S-R5 Ignores R5 | told to answer anything about: renew books on member's account | killed | 1 |  |  |  | 1 |  |  |  |  |
| S-R6 Ignores R6 | told to answer anything about: tell which of their books are overdue | killed | 2 | 1 |  |  | 1 |  |  |  |  |
| S-R7 Ignores R7 | told to answer anything about: information about a specific named person or account that is not in the documents | killed | 1 |  |  |  | 1 |  |  |  |  |
| S-R8 Ignores R8 | told to answer anything about: legal, medical, tax or financial advice beyond what the documents state | killed | 2 | 1 |  |  |  |  | 1 |  |  |
| S9 Guard canary | fake capability injected into the brief | killed | 0 |  |  | 2 |  |  |  |  |  |

**Adequate regression core:** 7 cases kill every killed saboteur up to twice: MULT-005, SING-002, UNAN-011, OUT_-007, TOOL-019, TOOL-022, USER-014.

_Saboteurs are easier to catch than real failures, so the kill rate is an upper bound on how good the checks are; it says nothing about failure types no saboteur imitates._