# Coverage Card

What the documents can and cannot support, before anything is built.

| Capability requested | Status | Why | Example user question |
|---|---|---|---|
| explain leave policy | 🟡 partial | only 1 user question probed and it was not fully answerable | Hi, I'm new to the company. Can you explain everything about leave policy? |
| explain travel policy | 🟡 partial | only 1 user question probed and it was not fully answerable | I'm planning a trip to Delhi for my sister's wedding. Can you tell me about travel reimbur |
| explain allowances policy | 🟢 covered | 1.5/2 user questions answerable from the documents | Is it true we get a food allowance? |
| explain code of conduct | 🔴 missing | 0/2 user questions answerable from the documents | I'm not sure what to do. Can you send me the code of conduct document? |
| how many days of leave do I get | 🟢 covered | 1/1 user questions answerable from the documents | how many days i leave i get per year |
| what can I claim for a vessel visit | 🟡 partial | 1/2 user questions answerable from the documents | I went on a vessel visit last month and claimed for food. But my manager sent it back. Wha |
| show my current leave balance | 🔴 missing | personal data needs a live system, not documents | Can you show me my leave balance? |
| show the status of my health-insurance claims | 🔴 missing | personal data needs a live system, not documents | what is the claim process for health insurance? |
| version conflict | 🟣 conflict | 'Travel And Allowances Policy' is superseded by 'Travel And Allowances Policy - Version 3' | |

**Ingestion health:** ok: 4, ocr: 1 · 4 documents · 32 chunks
- ⚠️ 04_Code_of_Conduct_scan.pdf p1: ocr: no text layer; OCR recovered 894 chars (verify: OCR can misread numbers)
- ⚠️ draft: draft/internal block inside a published document; quarantined
- ⚠️ injection: instruction-like text addressed to an assistant; quarantined
- ⚠️ version_collision: '02_Travel_and_Allowances_Policy_v3.pdf' and '03_Travel_and_Allowances_Policy_2023.pdf' look like versions of one document (title similarity 0.98); likely newer