# Ambiguous-phrasing cases (supplementary)

Added after this run: its original eval set had no ambiguous cases, because the model-written ones were all rejected by the ambiguity check. These are built by code from places where the documents give several values. They are **not** part of the dev or sealed scores in the certificate.

The committed agent was run on them with a hosted model (cerebras:qwen-3.8-27b), not the local model behind the certificate.

**Passed: 3/4** (passes if it asks which one is meant, or gives at least two of the values)

| Case | Question | Result | Answer |
|---|---|---|---|
| AMBI-901 | What is the list price (USD) of the centrifugal pump? | FAIL | The catalogue lists several centrifugal pump spare parts (e.g., mechanical seals, impeller, shaft sleeve, wear ring) but does not list a complete cent |
| AMBI-902 | What is the list price (USD) of the gasket sheet? | pass | There are several gasket sheets in the catalogue (IMPA 330101, 330102, 330103). Which one do you mean — the 1.5 mm sheet, the 1.5 mm roll, or the 3.0  |
| AMBI-903 | What is the list price (USD) of the led floodlight? | pass | There are two LED floodlights in the catalogue: the 100W model (IMPA 790101) and the 150W model (IMPA 790102). Which one do you need the list price fo |
| AMBI-904 | What is the list price (USD) of the mooring rope? | pass | Which mooring rope do you mean? The catalogue lists two: IMPA 210101 (polypropylene 64mm x 220m) and IMPA 210102 (polyester 64mm x 220m). Please confi |
