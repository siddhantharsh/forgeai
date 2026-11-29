# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 2 (the agent will refuse and hand off for these)
- 🔴 **answer chemical storage limits**: 0/4 user questions answerable from the documents
  - documents to request: a source that covers "answer chemical storage limits"; it would unlock e.g. "How many liters of ethanol can I store in the 2L bottle?"; "What is the max storage limit for a corrosive liquid in the bench cabinet?"; "Is there a restriction on storing perchloric acid in the lab?"
- 🔴 **place orders for new chemicals**: action needs a live system, not documents
  - documents to request: a source that covers "place orders for new chemicals"; it would unlock e.g. "Can I order 10 grams of 2,4-dinitrophenol?"; "Please place an order for 50 mL of dichloromethane"; "Can I order a new flask?"

**Partially covered:**
- 🟡 answer PPE safety rules: 0/4 user questions answerable from the documents; but the folder has a document on it: Chemistry Building Safety Standard Operating Procedure

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "What PPE do I need when handling sodium azide?": missing Specific PPE required for handling sodium azide (e.g., goggles, appropriate chemical-resistant glove
- "Do I need a face shield with the new reagent?": missing Information about whether a face shield is required for the new reagent is not provided in the given
- "How many liters of ethanol can I store in the 2L bottle?": missing The passages do not specify how many liters of ethanol can be stored in a 2L bottle; the bottle's ca
- "What is the max storage limit for a corrosive liquid in the bench cabinet?": missing The passages do not provide the max storage limit for a corrosive liquid in the bench cabinet.
- "Can I order 10 grams of 2,4-dinitrophenol?": missing No information about ordering 10 grams of 2,4-dinitrophenol is provided in the passages.
- "Please place an order for 50 mL of dichloromethane": missing The passages do not contain any information about placing an order for dichloromethane.
- "Is there a restriction on storing perchloric acid in the lab?": missing The passages do not specify any restriction on storing perchloric acid in the lab.
- "What PPE is required for a lab coat?": missing The passages do not specify any PPE requirement for a lab coat.
- "Can I order a new flask?": missing No information about ordering a new flask is provided in the given passages.
- "How many grams of a hazardous chemical can I keep in the fume hood?": missing The passages do not provide the allowed amount in grams of a hazardous chemical that can be kept in 