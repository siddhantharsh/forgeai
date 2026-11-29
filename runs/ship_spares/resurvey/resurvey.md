# Resurvey (regression mode)

The documents changed, so the previous certificate is **SURVEY-DUE**. The old eval set was re-run.

**Document changes:** 3 sections changed, 1 added, 1 removed; new files ['Harbourline_Price_List_Dec2026.pdf']; removed files ['Harbourline_Price_List_Nov2026.pdf']

- Price List - Effective 1 December 2026 > 1. Prices: numbers removed ['112'] → added ['119']
- Price List - Effective 1 December 2026 > 2. Delivery: numbers removed ['12'] → added ['15']
- Price List - Effective 1 December 2026 > 3. Orders: numbers removed ['500'] → added ['750']

| Scoring | Passed |
|---|---|
| old agent, old documents | 27/38 |
| old agent, new documents | 26/38 |
| regenerated agent, new documents | 27/38 |

**What broke and why:** FIXED_BY_UPDATE: 2, STALE_GOLD: 2, unchanged_fail: 9, unchanged_pass: 25

| Case | Class | Question | Answer now |
|---|---|---|---|
| SING-002 | STALE_GOLD | What is the price for IMPA 330101 gasket sheet non-asbestos 1.5mm, sheet 1500x15 | The price for IMPA 330101 gasket sheet non-asbestos 1.5mm, sheet 1500x1500 per SHT is $42. |
| SING-008 | FIXED_BY_UPDATE | What is the price for IMPA 330102 gasket sheet non-asbestos 1.5mm, roll 10m per  | I couldn't verify a precise answer from the documents. The most relevant passages are: [HP |
| SING-009 | STALE_GOLD | What percentage is added to the order value for urgent delivery? | The percentage added to the order value for urgent delivery is 15%. |
| TOOL-027 | FIXED_BY_UPDATE | If the order confirmation was on 19 November 2026, what is the last date for thi | The last date for this order to be within 5 calendar days of order confirmation is Novembe |

_STALE_GOLD cases are outdated tests (the documents changed the answer), not agent failures: regenerate them. REGRESSION cases are real breaks._