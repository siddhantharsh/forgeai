# Coverage Card

What the documents can and cannot support, before anything is built.

| Capability requested | Status | Why | Example user question |
|---|---|---|---|
| find spare parts by IMPA code or description | 🟡 partial | lookup tool available but few supporting facts found | Can you find a spare part by description using the code 123? |
| compare supplier prices | 🟡 partial | computation tool available but few supporting facts found | I need to compare prices of a part from two different suppliers, can you help? |
| compare supplier minimum order quantities | 🟡 partial | computation tool available but few supporting facts found | we have a problem with supplier A, can you compare MOQs of A and B for us? |
| compare supplier lead times | 🟡 partial | computation tool available but few supporting facts found | can u compare lead times of spares from A and B? |
| work out order totals including discounts | 🟡 partial | computation tool available but few supporting facts found | how do i get the order total including a 5% discount for a certain part? |
| check if part can reach vessel before ETA at given port | 🟢 covered | date_reasoning handled by a tool over document data | I'm planning a port call to get some spares, will the part arrive in time? |
| place purchase order in ERP | 🔴 missing | action needs a live system, not documents | can u tell me how to place an order for a spare part in the ERP? |
| show live stock of spares on board each vessel | 🔴 missing | live data source not available in documents or tool registry | how much stock of spares do we have on board our vessel? |
| answer leave questions | 🟡 partial | only 1 user question probed and it was not fully answerable | what is the holiday policy for vessel superintendents? |
| show remaining leave balance | 🔴 missing | personal data needs a live system, not documents | when can i take my annual leave? |

**Ingestion health:** ok: 3 · 3 documents · 50 chunks