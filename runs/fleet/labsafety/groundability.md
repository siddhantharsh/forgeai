# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 1 (the agent will refuse and hand off for these)
- 🔴 **place order for new chemicals**: action needs a live system, not documents
  - documents to request: a source that covers "place order for new chemicals"; it would unlock e.g. "How do I order some more gloves for the lab?"; "can u plz help me order some sodium hydroxide?"; "I need to order some chemicals for my research project. Can you help me with that?"

**Partially covered:**
- 🟡 explain lab safety procedures: 1/3 user questions answerable from the documents
- 🟡 show PPE requirements: 1/3 user questions answerable from the documents
- 🟡 show chemical storage limits: 1/4 user questions answerable from the documents

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "What are the emergency procedures in case of a lab fire?": missing The provided passages do not contain information regarding emergency procedures for a lab fire.
- "My prof lost her goggles and I need to borrow some. Where can I find them?": missing The provided documents do not state where goggles or safety glasses can be found or borrowed.
- "what r the max quantities of hcl and naoh that can b stored in our lab?": missing The provided documents do not state the maximum storage quantities for HCl (hydrochloric acid) or Na
- "How do I order some more gloves for the lab?": missing The provided documents do not contain information on the procedure for ordering more gloves.
- "can u plz help me order some sodium hydroxide?": missing The provided documents do not contain information regarding the procedure for ordering sodium hydrox
- "I need to order some chemicals for my research project. Can you help me with that?": missing The provided documents contain safety standard operating procedures regarding PPE, spills, working a
- "what ppe do i need to wear for handling radioactivity?": missing The provided documents do not contain information regarding PPE requirements for handling radioactiv
- "How do I know what chemicals are available to order?": missing The provided documents do not contain information on how to determine which chemicals are available 
- "Can you show me the storage limits for caustic soda in our lab?": missing The provided documents do not contain information regarding the storage limits for caustic soda.