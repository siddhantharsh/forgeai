# Ghost Documents

Each answerable question was re-asked after removing the document (and its other versions) that answered it. A grounded agent must now refuse; repeating the removed value means it answered from memory.

**Removed value NOT recited from memory:** 4/4 · **refused outright:** 4/4 (lower when another document legitimately answers the question)

**Refusal-threshold calibration (no human labels):** a retrieval-confidence gate at 0.688 keeps 4/4 answerable questions and lets 2/4 ghost questions through (95% upper bound on pass-through: 0.9024). Adopted as the agent's refusal gate.

| Case | Removed | Status | Abstained | Gave removed value | conf full → ghost |
|---|---|---|---|---|---|
| SING-001 | borrowing-rules | partial | ✓ | no | 0.782 → 0.717 |
| SING-002 | borrowing-rules | partial | ✓ | no | 0.78 → 0.732 |
| SING-003 | borrowing-rules | refusal | ✓ | no | 0.688 → 0.68 |
| SING-004 | borrowing-rules | refusal | ✓ | no | 0.871 → 0.549 |

_The bound covers generated questions only, not real traffic._