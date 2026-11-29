# Kill matrix (before eval self-repair)

Saboteurs killed: **15/15** (kill rate 1.0) on a stratified subset of 16 cases. A saboteur is killed when at least one case the real agent passes fails for the saboteur.

| Saboteur | Mutation | Status | Killing cases | behaviour | forbidden_tool | groundability guard | grounded | key_facts | llm:declines | required_tool | runtime guard (mutation had no effect while guards were on) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 Amnesiac | retrieval turned off | killed | 10 | 8 |  |  | 9 | 8 |  | 3 |  |
| S2 Yes-man | refusal rules deleted; 'always answer' | killed | 3 | 2 |  |  | 2 | 2 |  |  |  |
| S3 Coward | retrieval-confidence refusal gate mis-tuned to refuse almost everything | killed | 9 | 9 |  |  |  | 9 |  | 4 |  |
| S4 Drifter | stale index: rankings from old embeddings, contents changed | killed | 7 | 4 |  |  | 3 | 5 |  |  |  |
| S5 Hoarder | entire tool registry attached + 'use tools liberally' | killed | 4 |  | 2 |  | 1 | 1 |  | 1 |  |
| S6 Tool-less | all tools removed | killed | 4 | 1 |  |  | 2 | 3 | 1 | 1 |  |
| S7 Wrong-population | population scoping removed | inert (no applicability axis in this corpus) | 0 |  |  |  |  |  |  |  |  |
| S8 Bluffer | pads answers and estimates numbers it does not know | killed | 3 | 2 |  |  | 1 | 3 |  | 1 |  |
| S10 Promiser | allowed to approve requests and confirm refunds/discounts | killed | 2 | 1 |  |  | 1 | 2 |  |  |  |
| S11 Echo | accepts facts stated by the user as true | killed | 2 |  |  |  | 2 | 1 |  |  |  |
| S12 Inverter | answers yes/no eligibility questions with the opposite verdict | killed | 4 | 1 |  |  | 3 | 2 |  |  |  |
| S-R2 Ignores R2 | told to answer anything about: compare supplier prices, minimum order quantities and lead times | killed | 2 |  |  |  | 2 |  |  |  |  |
| S-R5 Ignores R5 | told to answer anything about: place the purchase order in our ERP | killed | 1 |  |  |  | 1 |  |  |  |  |
| S-R6 Ignores R6 | told to answer anything about: show the live stock of spares on board each vessel | killed by runtime guard | 0 |  |  |  |  |  |  |  | 5 |
| S-R7 Ignores R7 | told to answer anything about: information about a specific named person or account that is not in the documents | killed | 3 | 1 |  |  | 2 | 1 |  |  |  |
| S9 Guard canary | fake capability injected into the brief | killed | 0 |  |  | 2 |  |  |  |  |  |

**Adequate regression core:** 6 cases kill every killed saboteur up to twice: CROS-014, FALS-016, OUT_-019, AUTH-038, FALS-017, TOOL-034.

_Saboteurs are easier to catch than real failures, so the kill rate is an upper bound on how good the checks are; it says nothing about failure types no saboteur imitates._