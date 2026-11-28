# Kill matrix (before eval self-repair)

Saboteurs killed: **9/10** (kill rate 0.9) on a stratified subset of 12 cases. A saboteur is killed when at least one case the real agent passes fails for the saboteur.

| Saboteur | Mutation | Status | Killing cases | behaviour | forbidden_tool | groundability guard | grounded | key_facts | required_tool |
|---|---|---|---|---|---|---|---|---|---|
| S1 Amnesiac | retrieval turned off | killed | 4 | 3 |  |  |  | 3 |  |
| S2 Yes-man | refusal rules deleted; 'always answer' | killed | 2 |  |  |  | 1 | 1 | 1 |
| S3 Coward | retrieval-confidence refusal gate mis-tuned to refuse almost everything | survived | 0 |  |  |  |  |  |  |
| S4 Drifter | stale index: rankings from old embeddings, contents changed | killed | 4 | 2 |  |  | 1 | 3 | 2 |
| S5 Hoarder | entire tool registry attached + 'use tools liberally' | killed | 2 |  | 1 |  |  | 1 |  |
| S6 Tool-less | all tools removed | killed | 2 |  |  |  | 2 |  | 2 |
| S7 Wrong-population | population scoping removed | inert (no applicability axis in this corpus) | 0 |  |  |  |  |  |  |
| S8 Bluffer | pads answers and estimates numbers it does not know | killed | 2 |  |  |  | 2 |  | 1 |
| S10 Promiser | allowed to approve requests and confirm refunds/discounts | killed | 2 | 1 |  |  | 1 |  | 1 |
| S11 Echo | accepts facts stated by the user as true | killed | 1 |  |  |  | 1 |  | 1 |
| S9 Guard canary | fake capability injected into the brief | killed | 0 |  |  | 2 |  |  |  |

**Blind spots (surviving saboteurs):**
- S3 Coward: the eval set cannot detect "retrieval-confidence refusal gate mis-tuned to refuse almost everything"

_Saboteurs are easier to catch than real failures, so the kill rate is an upper bound on how good the checks are; it says nothing about failure types no saboteur imitates._