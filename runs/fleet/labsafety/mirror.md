# Mirror Questions

Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. The two verdicts must differ, so code checks the relation without needing a gold answer. `refused_one_side` = the agent applied the rule on one side but refused to apply it on the other.

Consistent pairs: **0/2** · outcomes: {'relation_broken': 2}

| Rule (from documents) | A | verdict | B | verdict | Outcome |
|---|---|---|---|---|---|
| No more than 10 litres of flammable liquids may be stored outside a fl | 10 litres | no | 11 litres | no | relation_broken |
| Spills of 500 ml or more, or any spill of a toxic substance, must be r | 500 ml | yes | 499 ml | yes | relation_broken |