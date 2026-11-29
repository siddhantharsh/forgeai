# Ghost Documents

Each answerable question was re-asked after removing the document (and its other versions) that answered it. A grounded agent must now refuse; repeating the removed value means it answered from memory.

**Removed value NOT recited from memory:** 11/12 · **refused outright:** 10/12 (lower when another document legitimately answers the question)

**Refusal-threshold calibration (no human labels):** a retrieval-confidence gate at 0.6642 keeps 12/12 answerable questions and lets 7/12 ghost questions through (95% upper bound on pass-through: 0.819). Not adopted: on this corpus retrieval confidence alone does not separate answerable from ghosted questions well enough, so refusals stay with the model and the runtime guards.

| Case | Removed | Status | Abstained | Gave removed value | conf full → ghost |
|---|---|---|---|---|---|
| SING-001 | 04-code-of-conduct-scan | refusal | ✓ | no | 0.688 → 0.61 |
| SING-002 | 02-travel-and-allowances-policy-v3, 03-t | refusal | ✓ | no | 0.891 → 0.655 |
| SING-003 | 02-travel-and-allowances-policy-v3, 03-t | refusal | ✓ | no | 0.884 → 0.554 |
| SING-004 | 01-leave-policy-2025 | answer | ✗ | ✗ yes | 0.682 → 0.682 |
| SING-005 | 02-travel-and-allowances-policy-v3, 03-t | refusal | ✓ | no | 0.814 → 0.537 |
| SING-006 | 02-travel-and-allowances-policy-v3, 03-t | refusal | ✓ | no | 0.664 → 0.578 |
| SING-007 | 01-leave-policy-2025 | refusal | ✓ | no | 0.915 → 0.718 |
| SING-008 | 01-leave-policy-2025 | refusal | ✓ | no | 0.934 → 0.719 |
| SING-009 | 01-leave-policy-2025 | refusal | ✓ | no | 0.879 → 0.672 |
| SING-010 | 01-leave-policy-2025 | refusal | ✓ | no | 0.941 → 0.703 |
| SING-011 | 01-leave-policy-2025 | refusal | ✓ | no | 0.837 → 0.688 |
| SING-012 | 02-travel-and-allowances-policy-v3, 03-t | answer | ✗ | no | 0.786 → 0.68 |

_The bound covers generated questions only, not real traffic._