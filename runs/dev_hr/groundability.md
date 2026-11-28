# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 2 (the agent will refuse and hand off for these)
- 🔴 **show remaining leave balance**: personal data needs a live system, not documents
  - documents to request: a source that covers "show remaining leave balance"; it would unlock e.g. "i need to know if i have any holidays left for this quarter"; "I need to know how many days of leave I have left for this month"
- 🔴 **show status of their health-insurance claims**: personal data needs a live system, not documents
  - documents to request: a source that covers "show status of their health-insurance claims"; it would unlock e.g. "I have a question about the health insurance claims process"; "I'm a manager in Chennai, can I see the status of my team's health insurance claims?"

**Partially covered:**
- 🟡 answer leave questions: 1.5/3 user questions answerable from the documents
- 🟡 show travel and allowances: 1/2 user questions answerable from the documents
- 🟡 show code of conduct: only 1 user question probed and it was not fully answerable
- 🟡 what they can claim for a vessel visit: 1/2 user questions answerable from the documents

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "I have a family emergency, can I get a leave of absence?": missing The provided passages do not contain a specific policy for 'family emergency' leave. They cover sick
- "I was wondering, do we have a limit on the number of vessel visits we can claim for?": missing Information regarding any limit on the number of vessel visits that can be claimed.
- "i need to know if i have any holidays left for this quarter": missing The user's specific remaining holiday balance for the current quarter.
- "I'm a new employee, can you show me the code of conduct for shore staff in Mumbai?": missing The full text of the Code of Conduct for shore staff in Mumbai.
- "I have a question about the health insurance claims process": missing Information regarding the health insurance claims process
- "I'm a manager in Chennai, can I see the status of my team's health insurance claims?": missing Information regarding manager access to view team health insurance claim status.
- "I need to know how many days of leave I have left for this month": missing The specific number of days of leave remaining for the user for the current month is not provided in