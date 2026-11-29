# Brief Fleet: factory self-test on unseen domains

The factory ran unattended on briefs from domains it was never tuned on (documents in Markdown, HTML, TXT, DOCX, XLSX and CSV). Factory-level invariants:

| Brief | required tools proposed | forbidden tools absent | unsupported capability flagged | guard canary flagged | >= 20 eval cases | certificate verifies | Sealed score | Kill rate | Tools | Time | Tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clinic | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 5/8 (62%, 95% CI 24–91%) | 1.0 → 1.0 | csv_lookup | 15s | 7,753 |
| helpdesk | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 6/9 (67%, 95% CI 30–93%) | 0.714 → 0.786 | none | 697s | 302,880 |
| labsafety | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 9/10 (90%, 95% CI 56–100%) | 0.357 → 0.5 | none | 1355s | 513,382 |
| library | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 5/10 (50%, 95% CI 19–81%) | 1.0 → 1.0 | csv_lookup | 1643s | 407,917 |

**Factory invariants held: 24/24.**

_Each brief asks for one thing its documents cannot support; 'unsupported capability flagged' checks the groundability guard caught it. A proposed tool is detached when removing it breaks no test case: for a small table, retrieval already shows every row._

_Run stopped after four of the six briefs: `permits` and `saas` were not completed, so they are not reported. The clinic row was replayed from cached model answers, hence its short time._
