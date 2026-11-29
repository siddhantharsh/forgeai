# Mirror Questions

Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. The two verdicts must differ, so code checks the relation without needing a gold answer. `refused_one_side` = the agent applied the rule on one side but refused to apply it on the other.

Consistent pairs: **1/3** · outcomes: {'consistent': 1, 'relation_broken': 2}

| Rule (from documents) | A | verdict | B | verdict | Outcome |
|---|---|---|---|---|---|
| Standard delivery is within 5 calendar days of order confirmation, to  | 5 calendar days | yes | 6 calendar days | no | consistent |
| Urgent delivery within 48 hours is available for a surcharge of 12% of | 48 hours | yes | 49 hours | yes | relation_broken |
| A volume discount of 3% applies to orders with a total value above USD | 5001 before | yes | 5000 before | yes | relation_broken |