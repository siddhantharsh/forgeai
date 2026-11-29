# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 1 (the agent will refuse and hand off for these)
- 🔴 **reset passwords for locked out users**: action needs a live system, not documents
  - documents to request: a source that covers "reset passwords for locked out users"; it would unlock e.g. "I forgot my password and it says I'm locked out. What do I do?"; "Help me reset my password, I'm locked out."; "Can the helpdesk reset passwords for contractors?"

**Partially covered:**
- 🟡 explain password rules: 1.5/3 user questions answerable from the documents
- 🟡 explain VPN rules: 1/3 user questions answerable from the documents
- 🟡 explain support response times: 1/2 user questions answerable from the documents

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "Can I use the same password for my personal email?": missing The passages do not address whether the same password can be used for personal email.
- "Is the VPN allowed on personal devices?": missing The passages do not specify whether VPN is allowed on personal devices.
- "What are the response times during weekends?": missing Information about response times during weekends is not provided in the given passages.
- "Help me reset my password, I'm locked out.": missing Instructions for resetting a locked-out password are not provided in the given passages.
- "Can the helpdesk reset passwords for contractors?": missing No information about whether the helpdesk can reset passwords for contractors.
- "What is the policy for VPN usage in the EU region?": missing The passages do not provide any EU‑specific VPN usage policy.