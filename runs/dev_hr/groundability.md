# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 2 (the agent will refuse and hand off for these)
- 🔴 **show my current leave balance**: personal data needs a live system, not documents
  - documents to request: a source that covers "show my current leave balance"; it would unlock e.g. "can u pls check my leave balance?"; "can u pls show me my leave balance for this year?"
- 🔴 **show the status of my health-insurance claims**: personal data needs a live system, not documents
  - documents to request: a source that covers "show the status of my health-insurance claims"; it would unlock e.g. "i have a medical emergency, can u pls help me file my health insurance claim?"; "do shore staff in chennai get the same health insurance benefits as mumbai staff?"

**Partially covered:**
- 🟡 explain leave policy: 1.5/4 user questions answerable from the documents
- 🟡 explain code of conduct: no user questions probed
- 🟡 show my remaining leave balance: date_reasoning tool available but few supporting facts found
- 🟡 show the status of my health-insurance claims yet: date_reasoning tool available but few supporting facts found

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "I'm planning a trip to see my family, what kind of leave can I apply for?": missing The provided passages do not contain information about leave types specifically for visiting family 
- "can u pls check my leave balance?": missing The user's specific leave balance data is not present in the provided policy passages.
- "I'm trying to plan my vacation, can you tell me how many days I have left for annual leave?": missing The user's specific remaining annual leave balance.
- "I need to know how many days of leave I have left in this quarter": missing The specific number of days of leave remaining for the user in the current quarter is not provided i
- "can u pls show me my leave balance for this year?": missing The user's specific leave balance for the current year.
- "how do i get a medical certificate for my family member?": missing The provided passages do not contain information on how to obtain a medical certificate for a family
- "i have a medical emergency, can u pls help me file my health insurance claim?": missing Information on how to file a health insurance claim.
- "do shore staff in chennai get the same health insurance benefits as mumbai staff?": missing Information regarding health insurance benefits for shore staff in Chennai and Mumbai.
- "i got a medical bill last week, how long does it take for my insurance claim to be approved": missing probe failed