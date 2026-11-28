# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 3 (the agent will refuse and hand off for these)
- 🔴 **explain code of conduct**: 0/2 user questions answerable from the documents
  - documents to request: a source that covers "explain code of conduct"; it would unlock e.g. "I'm not sure what to do. Can you send me the code of conduct document?"; "What happens if I violate the code of conduct?"
- 🔴 **show my current leave balance**: personal data needs a live system, not documents
  - documents to request: a source that covers "show my current leave balance"; it would unlock e.g. "Can you show me my leave balance?"; "How many days i have left in my leave balance"
- 🔴 **show the status of my health-insurance claims**: personal data needs a live system, not documents
  - documents to request: a source that covers "show the status of my health-insurance claims"; it would unlock e.g. "what is the claim process for health insurance?"; "I'm still waiting for my health insurance claim to be approved. Can you help me?"; "can u show me my health insurance claim status pls?"

**Partially covered:**
- 🟡 explain leave policy: only 1 user question probed and it was not fully answerable
- 🟡 explain travel policy: only 1 user question probed and it was not fully answerable
- 🟡 what can I claim for a vessel visit: 1/2 user questions answerable from the documents

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "I'm not sure what to do. Can you send me the code of conduct document?": missing The user is asking for the document itself, but the provided passages only contain excerpts/titles o
- "What happens if I violate the code of conduct?": missing The passages do not specify the disciplinary actions or consequences for violating the code of condu
- "I went on a vessel visit last month and claimed for food. But my manager sent it back. What can I do?": missing The provided documents do not contain information regarding the procedure to follow if a manager rej
- "Can you show me my leave balance?": missing The provided documents contain leave policies and accrual rates, but they do not contain the user's 
- "How many days i have left in my leave balance": missing The provided documents contain the policies regarding leave accrual and entitlements, but they do no
- "what is the claim process for health insurance?": missing The provided documents do not contain information regarding the claim process for health insurance; 
- "can u show me my health insurance claim status pls?": missing The provided documents contain information regarding travel advances and expense claims for travel a