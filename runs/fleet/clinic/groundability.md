# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 2 (the agent will refuse and hand off for these)
- 🔴 **explain fee policies**: 0.5/3 user questions answerable from the documents
  - documents to request: a source that covers "explain fee policies"; it would unlock e.g. "do u take insurance?"; "what are the fees for a first time patient?"; "do u have any discounts for students?"
- 🔴 **book an appointment**: action needs a live system, not documents
  - documents to request: a source that covers "book an appointment"; it would unlock e.g. "can i get an appt with dr smith this week?"; "i dont know the doc i need to see, can u help me choose?"; "can i book an appt for my kid?"

**Partially covered:**
- 🟡 explain appointment policies: no user questions probed

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "do u take insurance?": missing The provided documents do not mention whether the clinic accepts insurance.
- "can i get an appt with dr smith this week?": missing The provided passages do not contain information regarding Dr. Smith's schedule or availability.
- "i dont know the doc i need to see, can u help me choose?": missing The provided documents do not contain information to help the user choose a document; they only cont
- "can i book an appt for my kid?": missing The provided passages do not state whether appointments can be booked for children, although they do
- "can u book an appt online?": missing The provided documents do not contain information regarding whether appointments can be booked onlin
- "do u have any discounts for students?": missing The provided documents do not contain information regarding student discounts.
- "i need to see a specialist, can u help me with that?": missing The provided documents list hours for general practice, pharmacy, and paediatrics, but they do not c
- "can i get a list of the doctors and their specialties?": missing The provided passages list departments (general practice, paediatrics, laboratory, pharmacy) but do 
- "can u book an appt for my mom?": missing The provided passages do not contain information regarding the process for booking appointments or w
- "what are the rules for cancelling an appt if its an emergency?": missing The provided text does not specify any rules or exceptions for cancelling an appointment in the even