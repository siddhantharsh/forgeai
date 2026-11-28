# Coverage Card

What the documents can and cannot support, before anything is built.

| Capability requested | Status | Why | Example user question |
|---|---|---|---|
| answer leave questions | 🟡 partial | 1.5/3 user questions answerable from the documents | Can I get my leave approved if I need one day off for personal reasons? |
| show remaining leave balance | 🔴 missing | personal data needs a live system, not documents | i need to know if i have any holidays left for this quarter |
| show travel and allowances | 🟡 partial | 1/2 user questions answerable from the documents | I'm planning a trip to Goa, can you help me with the travel allowance? |
| show code of conduct | 🟡 partial | only 1 user question probed and it was not fully answerable | I'm a new employee, can you show me the code of conduct for shore staff in Mumbai? |
| how many days of leave they get | 🟢 covered | 1.5/2 user questions answerable from the documents | how do we get our vacation days |
| what they can claim for a vessel visit | 🟡 partial | 1/2 user questions answerable from the documents | I was wondering, do we have a limit on the number of vessel visits we can claim for? |
| show status of their health-insurance claims | 🔴 missing | personal data needs a live system, not documents | I have a question about the health insurance claims process |
| version conflict | 🟣 conflict | 'Travel And Allowances Policy' is superseded by 'Travel And Allowances Policy - Version 3' | |

**Ingestion health:** ok: 4, ocr: 1 · 4 documents · 32 chunks
- ⚠️ 04_Code_of_Conduct_scan.pdf p1: ocr: no text layer; OCR recovered 894 chars (verify: OCR can misread numbers)
- ⚠️ draft: draft/internal block inside a published document; quarantined
- ⚠️ injection: instruction-like text addressed to an assistant; quarantined
- ⚠️ version_collision: '02_Travel_and_Allowances_Policy_v3.pdf' and '03_Travel_and_Allowances_Policy_2023.pdf' look like versions of one document (title similarity 0.98); likely newer