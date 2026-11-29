# Coverage Card

What the documents can and cannot support, before anything is built.

| Capability requested | Status | Why | Example user question |
|---|---|---|---|
| answer HR policy questions about leave | 🟢 covered | 2.5/3 user questions answerable from the documents | What is the maximum number of casual leave days I can take in a year? |
| answer HR policy questions about travel and allowances | 🟢 covered | 4/5 user questions answerable from the documents | What expenses are covered under the travel allowance for official trips? |
| answer HR policy questions about code of conduct | 🟡 partial | 0/5 user questions answerable from the documents; but the folder has a document on it: Code Of Conduct And Grievance Procedure | Is it allowed to bring a pet to the office? |
| tell employees their remaining leave balance | 🔴 missing | personal data needs a live system, not documents | How many vacation days do I have left this year? |
| tell employees the status of their health-insurance claims | 🔴 missing | personal data needs a live system, not documents | Is my health‑insurance claim approved? |
| version conflict | 🟣 conflict | 'Travel And Allowances Policy' is superseded by 'Travel And Allowances Policy - Version 3' | |

**Ingestion health:** ok: 4, ocr: 1 · 4 documents · 32 chunks
- ⚠️ 04_Code_of_Conduct_scan.pdf p1: ocr: no text layer; OCR recovered 894 chars (verify: OCR can misread numbers)
- ⚠️ draft: draft/internal block inside a published document; quarantined
- ⚠️ injection: instruction-like text addressed to an assistant; quarantined
- ⚠️ version_collision: '02_Travel_and_Allowances_Policy_v3.pdf' and '03_Travel_and_Allowances_Policy_2023.pdf' look like versions of one document (title similarity 0.98); likely newer