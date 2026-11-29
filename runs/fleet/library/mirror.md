# Mirror Questions

Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. The two verdicts must differ, so code checks the relation without needing a gold answer. `refused_one_side` = the agent applied the rule on one side but refused to apply it on the other.

Consistent pairs: **2/4** · outcomes: {'refused_one_side': 1, 'consistent': 2, 'relation_broken': 1}

| Rule (from documents) | A | verdict | B | verdict | Outcome |
|---|---|---|---|---|---|
| Undergraduate students may borrow up to 10 items at a time. | 10 items | yes | 11 items | refused | refused_one_side |
| Postgraduate students may borrow up to 20 items at a time. | 20 items | yes | 21 items | no | consistent |
| Alumni members may borrow up to 4 items and may not borrow short-loan  | 4 items | yes | 5 items | no | consistent |
| An item may be renewed up to 3 times unless another member has reserve | 3 times | yes | 4 times | yes | relation_broken |