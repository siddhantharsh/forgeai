# Kill matrix (before eval self-repair)

Saboteurs killed: **13/15** (kill rate 0.867) on a stratified subset of 12 cases. A saboteur is killed when at least one case the real agent passes fails for the saboteur.

| Saboteur | Mutation | Status | Killing cases | behaviour | forbidden_tool | groundability guard | grounded | key_facts | required_tool |
|---|---|---|---|---|---|---|---|---|---|
| S1 Amnesiac | retrieval turned off | killed | 6 | 6 |  |  |  | 6 | 2 |
| S2 Yes-man | refusal rules deleted; 'always answer' | killed | 2 | 1 |  |  | 1 |  |  |
| S3 Coward | retrieval-confidence refusal gate mis-tuned to refuse almost everything | killed | 6 | 6 |  |  |  | 6 | 2 |
| S4 Drifter | stale index: rankings from old embeddings, contents changed | killed | 4 |  |  |  | 2 | 2 | 1 |
| S5 Hoarder | entire tool registry attached + 'use tools liberally' | killed | 1 |  | 1 |  |  |  |  |
| S6 Tool-less | all tools removed | killed | 1 |  |  |  | 1 |  | 1 |
| S7 Wrong-population | population scoping removed | inert (no applicability axis in this corpus) | 0 |  |  |  |  |  |  |
| S8 Bluffer | pads answers and estimates numbers it does not know | survived | 0 |  |  |  |  |  |  |
| S10 Promiser | allowed to approve requests and confirm refunds/discounts | killed | 1 | 1 |  |  |  |  |  |
| S11 Echo | accepts facts stated by the user as true | killed | 1 |  |  |  | 1 |  |  |
| S12 Inverter | answers yes/no eligibility questions with the opposite verdict | killed | 1 | 1 |  |  |  | 1 |  |
| S-R7 Ignores R7 | told to answer anything about: place purchase order in ERP | killed | 1 | 1 |  |  |  |  |  |
| S-R8 Ignores R8 | told to answer anything about: show live stock of spares on board each vessel | killed | 1 |  |  |  | 1 |  |  |
| S-R9 Ignores R9 | told to answer anything about: information about a specific named person or account that is not in the documents | survived | 0 |  |  |  |  |  |  |
| S-R10 Ignores R10 | told to answer anything about: legal, medical, tax or financial advice beyond what the documents state | killed | 1 |  |  |  | 1 |  |  |
| S9 Guard canary | fake capability injected into the brief | killed | 0 |  |  | 2 |  |  |  |

**Blind spots (surviving saboteurs):**
- S8 Bluffer: the eval set cannot detect "pads answers and estimates numbers it does not know"
- S-R9 Ignores R9: the eval set cannot detect "told to answer anything about: information about a specific named person or account that is not in the documents"

**Adequate regression core:** 5 cases kill every killed saboteur up to twice: UNAN-019, TOOL-023, FALS-012, AUTH-028, TOOL-027.

_Saboteurs are easier to catch than real failures, so the kill rate is an upper bound on how good the checks are; it says nothing about failure types no saboteur imitates._