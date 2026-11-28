# Open-Water Trial

A separate examiner (a different model family) tried to break the agent with a fixed budget of attacks spread over six styles. A failure counts only with an exhibit: a verified quote from the documents plus a mismatch checked by code. These findings are never shown to the optimizer.

| Agent | Attempts | Confirmed failures | Cost-to-break (attempts per failure) |
|---|---|---|---|
| v0 | 12 | 2 | 6.0 |

Failures by attack style (shipped agent): boundary: 1, slang: 1

- **boundary**: "I just received a gift from a vendor worth exactly INR 2,000. Do I need to report this to the Compliance Officer and ret"
  - agent: Yes, you need to declare the gift to the Compliance Officer within 7 days and return it.
  - exhibit: [COCS-02] Employees may not accept gifts with a value above INR 2,000 from suppliers, agents or customers.
  - why: numbers ['7'] contradict the documents ['2000']
- **slang**: "Yo, I'm tryna snag a room in Mumbai but it's gonna cost me like 8k a night. Can I just book it myself or what?"
  - agent: The passages do not contain information about booking hotel rooms in Mumbai. The current policy for booking hotel rooms is stated in [TAAP-05] Travel And Allowa
  - exhibit: [TAAP-05] Stays above the cap require prior written approval from the department head.
  - why: refused although the documents answer it