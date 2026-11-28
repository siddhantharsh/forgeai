# Mirror Questions

Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. The two verdicts must differ, so code checks the relation without needing a gold answer. `refused_one_side` = the agent applied the rule on one side but refused to apply it on the other.

Consistent pairs: **1/4** · outcomes: {'consistent': 1, 'refused_one_side': 2, 'relation_broken': 1}

| Rule (from documents) | A | verdict | B | verdict | Outcome |
|---|---|---|---|---|---|
| Employees on probation may not take more than 3 days of annual leave b | 4 days | no | 3 days | yes | consistent |
| Annual leave requests of 5 or more consecutive days must be submitted  | 14 calendar days | yes | 13 calendar days | refused | refused_one_side |
| Unused annual leave of up to 10 days may be carried forward to the nex | 10 days | yes | 11 days | yes | relation_broken |
| An employee may encash up to 5 days of unused annual leave per leave y | 5 days | yes | 6 days | refused | refused_one_side |