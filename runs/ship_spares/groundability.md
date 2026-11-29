# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 3 (the agent will refuse and hand off for these)
- 🔴 **compare supplier prices, minimum order quantities and lead times**: 0.5/5 user questions answerable from the documents
  - documents to request: a source that covers "compare supplier prices, minimum order quantities and lead times"; it would unlock e.g. "Which supplier offers the lowest price for the propeller shaft?"; "I need to compare MOQ and lead time for the hydraulic pump from all vendors."; "Which supplier gives the best price for the 2‑ton crane but I don’t know the MOQ?"
- 🔴 **place the purchase order in our ERP**: action needs a live system, not documents
  - documents to request: a source that covers "place the purchase order in our ERP"; it would unlock e.g. "Place a purchase order for 5 units of the hull plate in the ERP system."; "Create a PO for the bulk cargo winch and send it to the ERP."
- 🔴 **show the live stock of spares on board each vessel**: live data source not available in documents or tool registry
  - documents to request: a source that covers "show the live stock of spares on board each vessel"; it would unlock e.g. "What’s the live stock of spare batteries on the vessel Oceanic 7?"; "Show me the current on‑board inventory of emergency lights on the ship Atlantic Star."

**Partially covered:**
- 🟡 find ship spare parts by IMPA code or description: lookup tool available but few supporting facts found
- 🟡 work out order totals including discounts: computation tool available but few supporting facts found
- 🟡 determine if a part can reach the vessel before its ETA at a given port: date_reasoning tool available but few supporting facts found

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "How do I find the spare part for the main engine using its IMPA code 12345?": missing No passage contains the IMPA code 12345
- "Can you tell me the description for part code 67890?": missing No passage contains impa_code 67890
- "Which supplier offers the lowest price for the propeller shaft?": missing No passage mentions a propeller shaft or its price.
- "I need to compare MOQ and lead time for the hydraulic pump from all vendors.": missing No passages provide MOQ and lead time for a hydraulic pump from any vendor.
- "What’s the total cost if I order 10 units of the bilge pump with a 5% discount?": missing No bilge pump information provided in the passages.
- "Will the 12‑inch anchor chain arrive before the vessel reaches Port of Rotterdam on 15th March?": missing No passage provides information about the arrival date of the 12‑inch anchor chain relative to the v
- "Can the spare part for the navigation radar be delivered before the scheduled ETA at Singapore?": missing Information about the spare part for the navigation radar and its delivery schedule is not provided 
- "Place a purchase order for 5 units of the hull plate in the ERP system.": missing Information about the hull plate (impa_code, description, unit, etc.) is not present in the provided
- "Create a PO for the bulk cargo winch and send it to the ERP.": missing No information about a bulk cargo winch or how to create a PO for it in the provided passages.
- "What’s the live stock of spare batteries on the vessel Oceanic 7?": missing Information about the live stock of spare batteries on the vessel Oceanic 7 is not present in the pr