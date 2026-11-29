# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 1 (the agent will refuse and hand off for these)
- 🔴 **book appointments for patients**: action needs a live system, not documents
  - documents to request: a source that covers "book appointments for patients"; it would unlock e.g. "I need to book an appointment with Dr. Lee next week."; "Can I schedule a dental appointment?"; "I want to book a prenatal checkup and a blood test, can I do both?"

**Partially covered:**
- 🟡 explain appointment policies: 1/2 user questions answerable from the documents
- 🟡 explain fee policies: 1/3 user questions answerable from the documents
- 🟡 provide opening hours of each department: 1/3 user questions answerable from the documents

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "I need to book an appointment with Dr. Lee next week.": missing Information about Dr. Lee's availability and how to book an appointment next week is not provided in
- "What is the fee for a vaccination?": missing The fee for a vaccination is not provided in the supplied passages.
- "Do you have any special hours for seniors?": missing Information about any special hours for seniors is not provided in the given passages.
- "Can I schedule a dental appointment?": missing Information on how to schedule a dental appointment is not provided in the given passages.
- "Is there a waiting list for new patients?": missing No information about a waiting list for new patients is provided in the given passages.
- "How much does a follow-up visit cost?": missing The passages do not provide the cost of a follow-up visit.
- "When is the oncology department open?": missing Information about the oncology department's opening hours is not provided in the given passages.
- "I want to book a prenatal checkup and a blood test, can I do both?": missing Information about booking prenatal checkups and blood tests, and whether they can be done together, 