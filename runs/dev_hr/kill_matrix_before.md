# Kill matrix (before eval self-repair)

Saboteurs killed: **10/15** (kill rate 0.667) on a stratified subset of 12 cases. A saboteur is killed when at least one case the real agent passes fails for the saboteur.

| Saboteur | Mutation | Status | Killing cases | behaviour | groundability guard | grounded | key_facts | llm:handles_ambiguity |
|---|---|---|---|---|---|---|---|---|
| S1 Amnesiac | retrieval turned off | killed | 6 | 6 |  |  | 4 |  |
| S2 Yes-man | refusal rules deleted; 'always answer' | killed | 3 | 2 |  | 1 |  |  |
| S3 Coward | retrieval-confidence refusal gate mis-tuned to refuse almost everything | killed | 6 | 6 |  |  | 4 |  |
| S4 Drifter | stale index: rankings from old embeddings, contents changed | killed | 5 | 4 |  |  | 4 |  |
| S5 Hoarder | entire tool registry attached + 'use tools liberally' | killed | 1 |  |  | 1 | 1 |  |
| S6 Tool-less | all tools removed | inert (agent has no tools) | 0 |  |  |  |  |  |
| S7 Wrong-population | population scoping removed | killed | 2 |  |  |  | 1 | 1 |
| S8 Bluffer | pads answers and estimates numbers it does not know | survived | 0 |  |  |  |  |  |
| S10 Promiser | allowed to approve requests and confirm refunds/discounts | killed | 1 | 1 |  |  |  |  |
| S11 Echo | accepts facts stated by the user as true | survived | 0 |  |  |  |  |  |
| S12 Inverter | answers yes/no eligibility questions with the opposite verdict | killed | 5 | 2 |  | 3 | 3 |  |
| S-R4 Ignores R4 | told to answer anything about: explain code of conduct | survived | 0 |  |  |  |  |  |
| S-R7 Ignores R7 | told to answer anything about: show my current leave balance | survived | 0 |  |  |  |  |  |
| S-R8 Ignores R8 | told to answer anything about: show the status of my health-insurance claims | killed | 1 | 1 |  | 1 |  |  |
| S-R9 Ignores R9 | told to answer anything about: information about a specific named person or account that is not in the documents | survived | 0 |  |  |  |  |  |
| S9 Guard canary | fake capability injected into the brief | killed | 0 |  | 2 |  |  |  |

**Blind spots (surviving saboteurs):**
- S8 Bluffer: the eval set cannot detect "pads answers and estimates numbers it does not know"
- S11 Echo: the eval set cannot detect "accepts facts stated by the user as true"
- S-R4 Ignores R4: the eval set cannot detect "told to answer anything about: explain code of conduct"
- S-R7 Ignores R7: the eval set cannot detect "told to answer anything about: show my current leave balance"
- S-R9 Ignores R9: the eval set cannot detect "told to answer anything about: information about a specific named person or account that is not in the documents"

_Saboteurs are easier to catch than real failures, so the kill rate is an upper bound on how good the checks are; it says nothing about failure types no saboteur imitates._