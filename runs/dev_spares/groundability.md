# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 2 (the agent will refuse and hand off for these)
- 🔴 **place purchase order in ERP**: action needs a live system, not documents
  - documents to request: a source that covers "place purchase order in ERP"; it would unlock e.g. "how do i place an order for a spare part through ur system?"
- 🔴 **show live stock of spares on board each vessel**: live data source not available in documents or tool registry
  - documents to request: a source that covers "show live stock of spares on board each vessel"; it would unlock e.g. "what's the stock level of spares on my vessel currently?"; "can u show me the stock levels of spares on all our vessels?"; "can u tell me the current stock levels on board vessel 123?"

**Partially covered:**
- 🟡 find spare parts by IMPA code: lookup tool available but few supporting facts found
- 🟡 compare supplier prices: computation tool available but few supporting facts found
- 🟡 compare supplier minimum order quantities: computation tool available but few supporting facts found
- 🟡 compare supplier lead times: computation tool available but few supporting facts found
- 🟡 calculate order totals including discounts: computation tool available but few supporting facts found
- 🟡 check if part can reach vessel before ETA: date_reasoning tool available but few supporting facts found

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "how do i search for spares by IMPA code?": missing Instructions or steps on how to search for spares by IMPA code.
- "can u find a spare by code e.g. 11-23-1234?": missing Information on how to find a spare by code (e.g., 11-23-1234) is not provided in the passages.
- "how do i compare prices for a certain spare part from different suppliers?": missing The provided passages contain specific prices for individual items from specific suppliers (Nordvik)
- "what r the lead times for a spare part from supplier x?": missing Lead times for spare parts from supplier X
- "can u tell me the best supplier for a certain spare part based on price & delivery time?": missing The user did not specify which spare part they are asking about, and the provided passages only list
- "how do i place an order for a spare part through ur system?": missing Instructions or steps on how to place an order for a spare part through the system.
- "can u tell me if a spare part will reach my vessel before its ETA?": missing The specific spare part in question, the vessel's ETA, and the current date/order date are not provi
- "what's the stock level of spares on my vessel currently?": missing Current stock levels of spares on the vessel
- "can u show me the stock levels of spares on all our vessels?": missing Stock levels of spares on all vessels
- "can u compare the MOQs of suppliers for a certain spare part?": missing MOQs of suppliers for a certain spare part