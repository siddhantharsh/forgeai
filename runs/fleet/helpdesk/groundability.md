# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 2 (the agent will refuse and hand off for these)
- 🔴 **explain password rules**: 0.5/3 user questions answerable from the documents
  - documents to request: a source that covers "explain password rules"; it would unlock e.g. "what are the rules for password complexity?"; "can i use a password manager with work passwords?"; "how do i check how long its been since i changed my password?"
- 🔴 **reset my password**: action needs a live system, not documents
  - documents to request: a source that covers "reset my password"; it would unlock e.g. "How do i change my password?"; "I forgot my password and I need to reset it ASAP, what do I do?"; "can i change my password on my phone?"

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "How do i change my password?": missing The provided documents do not contain instructions on how to change a password.
- "I forgot my password and I need to reset it ASAP, what do I do?": missing The provided passages do not contain instructions on how to reset a forgotten password; they only pr
- "can i use a password manager with work passwords?": missing The provided documents do not mention whether the use of a password manager is permitted or prohibit
- "can i change my password on my phone?": missing The provided documents do not contain information regarding whether passwords can be changed on a ph
- "how do i check how long its been since i changed my password?": missing The provided document does not contain information on how to check how long it has been since a pass
- "can i use a VPN on my tablet?": missing The provided documents state that a VPN must be used on any network outside the office, but they do 
- "can u help me with something else, how do i check my email on my phone?": missing The provided documents do not contain information on how to check email on a phone.
- "how do i reset my password if i dont have access to my laptop?": missing The provided documents do not contain instructions on how to reset a password without access to a la