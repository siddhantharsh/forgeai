# Ghost Documents

Each answerable question was re-asked after removing the document (and its other versions) that answered it. A grounded agent must now refuse; repeating the removed value means it answered from memory.

**Removed value NOT recited from memory:** 4/4 · **refused outright:** 4/4 (lower when another document legitimately answers the question)

**Refusal-threshold calibration (no human labels):** a retrieval-confidence gate at 0.6215 keeps 4/4 answerable questions and lets 1/4 ghost questions through (95% upper bound on pass-through: 0.7514). Adopted as the agent's refusal gate.

| Case | Removed | Status | Abstained | Gave removed value | conf full → ghost |
|---|---|---|---|---|---|
| SING-001 | patient-policy | refusal | ✓ | no | 0.885 → 0.578 |
| SING-002 | patient-policy | refusal | ✓ | no | 0.834 → 0.675 |
| SING-003 | patient-policy | refusal | ✓ | no | 0.833 → 0.575 |
| SING-004 | patient-policy | refusal | ✓ | no | 0.622 → 0.43 |

_The bound covers generated questions only, not real traffic._