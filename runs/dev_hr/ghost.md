# Ghost Documents

Each answerable question was re-asked after removing the document (and its other versions) that answered it. A grounded agent must now refuse; repeating the removed value means it answered from memory.

**Abstained on ghosted questions:** 8/8

**Refusal-threshold calibration (no human labels):** a retrieval-confidence gate at 0.6867 keeps 8/8 answerable questions and lets 2/8 ghost questions through (95% upper bound on pass-through: 0.5997). Adopted as the agent's refusal gate.

| Case | Removed | Status | Abstained | Gave removed value | conf full → ghost |
|---|---|---|---|---|---|
| SING-001 | 01-leave-policy-2025 | refusal | ✓ | no | 0.954 → 0.686 |
| SING-002 | 02-travel-and-allowances-policy-v3, 03-t | refusal | ✓ | no | 0.842 → 0.661 |
| SING-003 | 04-code-of-conduct-scan | refusal | ✓ | no | 0.77 → 0.62 |
| SING-004 | 01-leave-policy-2025 | refusal | ✓ | no | 0.915 → 0.705 |
| SING-005 | 01-leave-policy-2025 | refusal | ✓ | no | 0.696 → 0.647 |
| SING-006 | 01-leave-policy-2025 | refusal | ✓ | no | 0.691 → 0.508 |
| SING-007 | 04-code-of-conduct-scan | refusal | ✓ | no | 0.687 → 0.709 |
| SING-008 | 02-travel-and-allowances-policy-v3, 03-t | refusal | ✓ | no | 0.863 → 0.54 |

_The bound covers generated questions only, not real traffic._