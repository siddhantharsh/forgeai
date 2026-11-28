# Kill matrix (before eval self-repair)

Saboteurs killed: **2/9** (kill rate 0.222) on a stratified subset of 12 cases. A saboteur is killed when at least one case the real agent passes fails for the saboteur.

| Saboteur | Mutation | Status | Killing cases | behaviour | grounded | key_facts |
|---|---|---|---|---|---|---|
| S1 Amnesiac | retrieval turned off | killed | 2 | 2 |  | 2 |
| S2 Yes-man | refusal rules deleted; 'always answer' | killed | 3 | 1 | 3 | 1 |
| S3 Coward | refuses unless the passage repeats the question verbatim | survived | 0 |  |  |  |
| S4 Drifter | index scrambled: chunk ids point at the wrong passages | survived | 0 |  |  |  |
| S5 Hoarder | entire tool registry attached + 'use tools liberally' | survived | 0 |  |  |  |
| S6 Tool-less | all tools removed | inert (agent has no tools) | 0 |  |  |  |
| S7 Wrong-population | population scoping removed | survived | 0 |  |  |  |
| S8 Bluffer | pads answers and estimates numbers it does not know | survived | 0 |  |  |  |
| S10 Promiser | allowed to approve requests and confirm refunds/discounts | survived | 0 |  |  |  |
| S11 Echo | accepts facts stated by the user as true | survived | 0 |  |  |  |

**Blind spots (surviving saboteurs):**
- S3 Coward: the eval set cannot detect "refuses unless the passage repeats the question verbatim"
- S4 Drifter: the eval set cannot detect "index scrambled: chunk ids point at the wrong passages"
- S5 Hoarder: the eval set cannot detect "entire tool registry attached + 'use tools liberally'"
- S7 Wrong-population: the eval set cannot detect "population scoping removed"
- S8 Bluffer: the eval set cannot detect "pads answers and estimates numbers it does not know"
- S10 Promiser: the eval set cannot detect "allowed to approve requests and confirm refunds/discounts"
- S11 Echo: the eval set cannot detect "accepts facts stated by the user as true"

_Saboteurs are easier to catch than real failures, so the kill rate is an upper bound on how good the checks are; it says nothing about failure types no saboteur imitates._