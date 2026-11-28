# Ghost Documents

Each answerable question was re-asked after removing the document (and its other versions) that answered it. A grounded agent must now refuse; repeating the removed value means it answered from memory.

**Abstained on ghosted questions:** 5/8

**Refusal-threshold calibration (no human labels):** a retrieval-confidence gate at 0.7096 keeps 8/8 answerable questions and lets 3/8 ghost questions through (95% upper bound on pass-through: 0.7108). Adopted as the agent's refusal gate.

| Case | Removed | Status | Abstained | Gave removed value | conf full → ghost |
|---|---|---|---|---|---|
| SING-001 | nordvik-quotation-q-2026-118 | refusal | ✓ | no | 0.732 → 0.65 |
| SING-002 | harbourline-price-list-nov2026 | answer | ✗ | no | 0.817 → 0.817 |
| SING-003 | nordvik-quotation-q-2026-118 | refusal | ✓ | no | 0.753 → 0.753 |
| SING-004 | nordvik-quotation-q-2026-118 | refusal | ✓ | no | 0.768 → 0.768 |
| SING-005 | harbourline-price-list-nov2026 | answer | ✗ | no | 0.71 → 0.685 |
| SING-006 | nordvik-quotation-q-2026-118 | refusal | ✓ | no | 0.719 → 0.656 |
| SING-007 | harbourline-price-list-nov2026 | answer | ✗ | no | 0.792 → 0.708 |
| SING-008 | nordvik-quotation-q-2026-118 | refusal | ✓ | no | 0.804 → 0.603 |

_The bound covers generated questions only, not real traffic._