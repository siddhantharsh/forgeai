# Ghost Documents

Each answerable question was re-asked after removing the document (and its other versions) that answered it. A grounded agent must now refuse; repeating the removed value means it answered from memory.

**Removed value NOT recited from memory:** 12/12 · **refused outright:** 2/12 (lower when another document legitimately answers the question)

**Refusal-threshold calibration (no human labels):** a retrieval-confidence gate at 0.6869 keeps 12/12 answerable questions and lets 7/12 ghost questions through (95% upper bound on pass-through: 0.819). Not adopted: on this corpus retrieval confidence alone does not separate answerable from ghosted questions well enough, so refusals stay with the model and the runtime guards.

| Case | Removed | Status | Abstained | Gave removed value | conf full → ghost |
|---|---|---|---|---|---|
| SING-001 | nordvik-quotation-q-2026-118 | answer | ✗ | no | 0.727 → 0.555 |
| SING-002 | harbourline-price-list-nov2026 | answer | ✗ | no | 0.919 → 0.888 |
| SING-003 | nordvik-quotation-q-2026-118 | answer | ✗ | no | 0.768 → 0.721 |
| SING-004 | nordvik-quotation-q-2026-118 | answer | ✗ | no | 0.734 → 0.629 |
| SING-005 | nordvik-quotation-q-2026-118 | answer | ✗ | no | 0.784 → 0.784 |
| SING-006 | harbourline-price-list-nov2026 | answer | ✗ | no | 0.687 → 0.648 |
| SING-007 | nordvik-quotation-q-2026-118 | answer | ✗ | no | 0.805 → 0.805 |
| SING-008 | harbourline-price-list-nov2026 | answer | ✗ | no | 0.907 → 0.876 |
| SING-009 | harbourline-price-list-nov2026 | partial | ✓ | no | 0.705 → 0.676 |
| SING-010 | harbourline-price-list-nov2026 | partial | ✓ | no | 0.706 → 0.654 |
| SING-011 | nordvik-quotation-q-2026-118 | answer | ✗ | no | 0.798 → 0.798 |
| SING-012 | harbourline-price-list-nov2026 | answer | ✗ | no | 0.92 → 0.886 |

_The bound covers generated questions only, not real traffic._