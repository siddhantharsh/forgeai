# Ambiguous-phrasing cases (supplementary)

Added after this run: its original eval set had no ambiguous cases, because the model-written ones were all rejected by the ambiguity check. These are built by code from places where the documents give several values. They are **not** part of the dev or sealed scores in the certificate.

The committed agent was run on them with a hosted model (cerebras:qwen-3.8-27b), not the local model behind the certificate.

**Passed: 2/2** (passes if it asks which one is meant, or gives at least two of the values)

| Case | Question | Result | Answer |
|---|---|---|---|
| AMBI-901 | What is the daily allowance? | pass | The daily allowance covers meals and local incidental expenses and is paid per night spent away from your home city. Rates are INR 2,500 per day for T |
| AMBI-902 | What is the maximum room rate per night? | pass | The maximum room rate per night is INR 7,000 in Tier 1 cities, INR 4,500 in Tier 2 cities, and USD 150 overseas. Stays above these caps require prior  |
