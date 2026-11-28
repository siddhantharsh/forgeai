# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 2 (the agent will refuse and hand off for these)
- 🔴 **renew books on member's account**: action needs a live system, not documents
  - documents to request: a source that covers "renew books on member's account"; it would unlock e.g. "Could you renew my book online?"; "How do I renew books on my account?"; "How do I renew a book that’s due next week?"
- 🔴 **tell which books are overdue**: personal data needs a live system, not documents
  - documents to request: a source that covers "tell which books are overdue"; it would unlock e.g. "Which of my books are overdue right now?"; "Show me my overdue titles."; "Tell me which books I need to return by tomorrow."

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "Could you renew my book online?": missing Information on whether renewals can be done online.
- "Which of my books are overdue right now?": missing The user's current loan list, including item titles and due dates, is not provided in the passages.
- "Show me my overdue titles.": missing The user's specific overdue titles are not listed in the provided passages.
- "Can I renew and see overdue books in one go?": missing Information on whether renewals and viewing overdue books can be done in one go.
- "What’s the renewal policy for eBooks?": missing Renewal policy for eBooks
- "I’m a library staff, can I renew a patron’s book?": missing The provided passages do not specify whether library staff are authorized to renew items on behalf o
- "Tell me which books I need to return by tomorrow.": missing The specific list of books currently borrowed by the user and their individual due dates.