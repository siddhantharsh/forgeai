# Mirror Questions

Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. The two verdicts must differ, so code checks the relation without needing a gold answer. `refused_one_side` = the agent applied the rule on one side but refused to apply it on the other.

Consistent pairs: **1/1** · outcomes: {'consistent': 1}

| Rule (from documents) | A | verdict | B | verdict | Outcome |
|---|---|---|---|---|---|
| Appointments must be cancelled at least 24 hours in advance. | 24 hours | yes | 23 hours | no | consistent |