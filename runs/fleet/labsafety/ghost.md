# Ghost Documents

Each answerable question was re-asked after removing the document (and its other versions) that answered it. A grounded agent must now refuse; repeating the removed value means it answered from memory.

**Removed value NOT recited from memory:** 4/4 · **refused outright:** 4/4 (lower when another document legitimately answers the question)

**Refusal-threshold calibration (no human labels):** a retrieval-confidence gate at 0.6225 keeps 4/4 answerable questions and lets 0/4 ghost questions through (95% upper bound on pass-through: 0.5271). Adopted as the agent's refusal gate.

| Case | Removed | Status | Abstained | Gave removed value | conf full → ghost |
|---|---|---|---|---|---|
| SING-001 | lab-safety-sop | refusal | ✓ | no | 0.623 → 0.0 |
| SING-002 | lab-safety-sop | refusal | ✓ | no | 0.932 → 0.0 |
| SING-003 | lab-safety-sop | refusal | ✓ | no | 0.834 → 0.0 |
| SING-004 | lab-safety-sop | refusal | ✓ | no | 0.892 → 0.0 |

_The bound covers generated questions only, not real traffic._