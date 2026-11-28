# Mirror Questions

Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. The two verdicts must differ, so code checks the relation without needing a gold answer. `refused_one_side` = the agent applied the rule on one side but refused to apply it on the other.

Consistent pairs: **0/3** · outcomes: {'refused_one_side': 1, 'unclear': 1, 'relation_broken': 1}

| Rule (from documents) | A | verdict | B | verdict | Outcome |
|---|---|---|---|---|---|
| Standard delivery is within 5 calendar days of order confirmation. | 5 calendar days | yes | 6 calendar days | refused | refused_one_side |
| Urgent delivery is within 48 hours. | 48 hours | refused | 49 hours | refused | unclear |
| A volume discount of 3% applies to orders with a total value above USD | 5001 before | yes | 5000 before | yes | relation_broken |