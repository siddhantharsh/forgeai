# Mirror Questions

Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. The two verdicts must differ, so code checks the relation without needing a gold answer. `refused_one_side` = the agent applied the rule on one side but refused to apply it on the other.

Consistent pairs: **3/6** · outcomes: {'relation_broken': 3, 'consistent': 3}

| Rule (from documents) | A | verdict | B | verdict | Outcome |
|---|---|---|---|---|---|
| Shore staff accrue 21 working days of annual leave per leave year. | 51 units | yes | 50 units | yes | relation_broken |
| Employees on probation may not take more than 3 days of annual leave b | 4 days | no | 3 days | no | relation_broken |
| Annual leave requests of 5 or more consecutive days must be submitted  | 14 calendar days | yes | 13 calendar days | no | consistent |
| an employee who has completed at least 24 months of continuous service | 5 days | yes | 6 days | no | consistent |
| accrued but unused annual leave up to a maximum of 30 days is paid out | 30 days | yes | 31 days | no | consistent |
| A medical certificate from a registered medical practitioner is requir | 3 consecutive days | yes | 2 consecutive days | yes | relation_broken |