# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 3 (the agent will refuse and hand off for these)
- 🔴 **place purchase order in ERP**: action needs a live system, not documents
  - documents to request: a source that covers "place purchase order in ERP"; it would unlock e.g. "can u tell me how to place an order for a spare part in the ERP?"
- 🔴 **show live stock of spares on board each vessel**: live data source not available in documents or tool registry
  - documents to request: a source that covers "show live stock of spares on board each vessel"; it would unlock e.g. "how much stock of spares do we have on board our vessel?"
- 🔴 **show remaining leave balance**: personal data needs a live system, not documents
  - documents to request: a source that covers "show remaining leave balance"; it would unlock e.g. "when can i take my annual leave?"; "can u show me my leave balance and the company's holiday policy?"

**Partially covered:**
- 🟡 find spare parts by IMPA code or description: lookup tool available but few supporting facts found
- 🟡 compare supplier prices: computation tool available but few supporting facts found
- 🟡 compare supplier minimum order quantities: computation tool available but few supporting facts found
- 🟡 compare supplier lead times: computation tool available but few supporting facts found
- 🟡 work out order totals including discounts: computation tool available but few supporting facts found
- 🟡 answer leave questions: only 1 user question probed and it was not fully answerable

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "Can you find a spare part by description using the code 123?": missing No spare part with code 123 is found in the provided passages.
- "how do i look up a part using its description?": missing Instructions or method for looking up a part using its description.
- "I need to compare prices of a part from two different suppliers, can you help?": missing The specific part to be compared and the second supplier's price are not provided in the passages.
- "we have a problem with supplier A, can you compare MOQs of A and B for us?": missing MOQs for suppliers A and B
- "can u compare lead times of spares from A and B?": missing The question asks for a comparison of lead times from suppliers 'A' and 'B', but the provided passag
- "how do i get the order total including a 5% discount for a certain part?": missing The specific formula or method to calculate the order total including a 5% discount for a certain pa
- "can u tell me how to place an order for a spare part in the ERP?": missing Instructions on how to place an order for a spare part in the ERP system.
- "how much stock of spares do we have on board our vessel?": missing The provided passages are catalogue entries containing item descriptions, prices, and lead times, bu
- "what is the holiday policy for vessel superintendents?": missing Holiday policy for vessel superintendents
- "when can i take my annual leave?": missing Information regarding annual leave policies or schedules.