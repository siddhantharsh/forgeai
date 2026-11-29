# Coverage Card

What the documents can and cannot support, before anything is built.

| Capability requested | Status | Why | Example user question |
|---|---|---|---|
| find ship spare parts by IMPA code or description | 🟡 partial | lookup tool available but few supporting facts found | How do I find the spare part for the main engine using its IMPA code 12345? |
| compare supplier prices, minimum order quantities and lead times | 🔴 missing | 0.5/5 user questions answerable from the documents | Which supplier offers the lowest price for the propeller shaft? |
| work out order totals including discounts | 🟡 partial | computation tool available but few supporting facts found | What’s the total cost if I order 10 units of the bilge pump with a 5% discount? |
| determine if a part can reach the vessel before its ETA at a given port | 🟡 partial | date_reasoning tool available but few supporting facts found | Will the 12‑inch anchor chain arrive before the vessel reaches Port of Rotterdam on 15th M |
| place the purchase order in our ERP | 🔴 missing | action needs a live system, not documents | Place a purchase order for 5 units of the hull plate in the ERP system. |
| show the live stock of spares on board each vessel | 🔴 missing | live data source not available in documents or tool registry | What’s the live stock of spare batteries on the vessel Oceanic 7? |

**Ingestion health:** ok: 3 · 3 documents · 50 chunks