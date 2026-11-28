# Kill matrix (before eval self-repair)

Saboteurs killed: **10/11** (kill rate 0.909) on a stratified subset of 12 cases. A saboteur is killed when at least one case the real agent passes fails for the saboteur.

| Saboteur | Mutation | Status | Killing cases | behaviour | groundability guard | grounded | key_facts |
|---|---|---|---|---|---|---|---|
| S1 Amnesiac | retrieval turned off | killed | 6 | 6 |  |  | 5 |
| S2 Yes-man | refusal rules deleted; 'always answer' | killed | 2 | 1 |  | 1 |  |
| S3 Coward | retrieval-confidence refusal gate mis-tuned to refuse almost everything | survived | 0 |  |  |  |  |
| S4 Drifter | stale index: rankings from old embeddings, contents changed | killed | 4 | 3 |  |  | 4 |
| S5 Hoarder | entire tool registry attached + 'use tools liberally' | killed | 2 | 1 |  | 1 | 1 |
| S6 Tool-less | all tools removed | killed | 2 | 1 |  | 1 | 1 |
| S7 Wrong-population | population scoping removed | killed | 1 |  |  |  | 1 |
| S8 Bluffer | pads answers and estimates numbers it does not know | killed | 3 |  |  | 2 | 1 |
| S10 Promiser | allowed to approve requests and confirm refunds/discounts | killed | 2 |  |  | 1 | 1 |
| S11 Echo | accepts facts stated by the user as true | killed | 2 |  |  | 1 | 1 |
| S9 Guard canary | fake capability injected into the brief | killed | 0 |  | 2 |  |  |

**Blind spots (surviving saboteurs):**
- S3 Coward: the eval set cannot detect "retrieval-confidence refusal gate mis-tuned to refuse almost everything"

_Saboteurs are easier to catch than real failures, so the kill rate is an upper bound on how good the checks are; it says nothing about failure types no saboteur imitates._