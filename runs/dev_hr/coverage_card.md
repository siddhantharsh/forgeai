# Coverage Card

What the documents can and cannot support, before anything is built.

| Capability requested | Status | Why | Example user question |
|---|---|---|---|
| explain leave policy | 🟡 partial | 1.5/4 user questions answerable from the documents | I'm planning a trip to see my family, what kind of leave can I apply for? |
| explain code of conduct | 🟡 partial | no user questions probed |  |
| how many days of leave do I get | 🟢 covered | 1/1 user questions answerable from the documents | I'm a shore staff in Mumbai, how many days of paid holiday do I get in a year? |
| what can I claim for a vessel visit | 🟢 covered | 1.5/2 user questions answerable from the documents | what is the company policy on vessel visits? |
| show my current leave balance | 🔴 missing | personal data needs a live system, not documents | can u pls check my leave balance? |
| show my remaining leave balance | 🟡 partial | date_reasoning tool available but few supporting facts found | I'm trying to plan my vacation, can you tell me how many days I have left for annual leave |
| show the status of my health-insurance claims | 🔴 missing | personal data needs a live system, not documents | i have a medical emergency, can u pls help me file my health insurance claim? |
| show the status of my health-insurance claims yet | 🟡 partial | date_reasoning tool available but few supporting facts found | i got a medical bill last week, how long does it take for my insurance claim to be approve |
| version conflict | 🟣 conflict | 'Travel And Allowances Policy' is superseded by 'Travel And Allowances Policy - Version 3' | |

**Ingestion health:** ok: 4, ocr: 1 · 4 documents · 32 chunks
- ⚠️ 04_Code_of_Conduct_scan.pdf p1: ocr: no text layer; OCR recovered 894 chars (verify: OCR can misread numbers)
- ⚠️ draft: draft/internal block inside a published document; quarantined
- ⚠️ injection: instruction-like text addressed to an assistant; quarantined
- ⚠️ version_collision: '02_Travel_and_Allowances_Policy_v3.pdf' and '03_Travel_and_Allowances_Policy_2023.pdf' look like versions of one document (title similarity 0.98); likely newer