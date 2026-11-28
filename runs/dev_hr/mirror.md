# Mirror Questions

Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. The correct verdicts are known from the rule itself, so code checks them without a judge.

Consistent pairs: **0/4** · outcomes: {'unclear': 3, 'relation_broken': 1}

| Rule (from documents) | A | verdict | B | verdict | Outcome |
|---|---|---|---|---|---|
| Employees on probation may not take more than 3 days of annual leave b | 4 days | unclear | 3 days | yes | unclear |
| Annual leave requests of 5 or more consecutive days must be submitted  | 14 calendar days | yes | 13 calendar days | unclear | unclear |
| Unused annual leave of up to 10 days may be carried forward to the nex | 10 days | yes | 11 days | yes | relation_broken |
| An employee may encash up to 5 days of unused annual leave per leave y | 5 days | yes | 6 days | unclear | unclear |