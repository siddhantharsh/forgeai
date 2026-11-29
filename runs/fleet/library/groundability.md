# Groundability guard

Every capability the brief promised, checked against the documents *before* building, using questions written by a model that never saw the documents.

**Blocking gaps:** 2 (the agent will refuse and hand off for these)
- 🔴 **renew books on member's account**: action needs a live system, not documents
  - documents to request: a source that covers "renew books on member's account"; it would unlock e.g. "I need to renew my copies of 'Algorithms' and 'Data Structures'. Can you do that for me?"; "renew my 'Machine Learning' book"
- 🔴 **tell which of their books are overdue**: personal data needs a live system, not documents
  - documents to request: a source that covers "tell which of their books are overdue"; it would unlock e.g. "Which of my books are overdue right now?"; "hey, which of my books are past due?"

**Partially covered:**
- 🟡 explain loan periods: 1/2 user questions answerable from the documents
- 🟡 explain fines: 1.5/3 user questions answerable from the documents

**Realistic user questions the documents cannot answer** (these become refusal tests):
- "I need to renew my copies of 'Algorithms' and 'Data Structures'. Can you do that for me?": missing The provided passages only contain information about loan periods for different item types; they do 
- "Which of my books are overdue right now?": missing The provided documents contain library rules and loan periods, but they do not contain any informati
- "Is there a different loan period for reference books?": missing The provided passages do not contain information regarding loan periods for reference books.
- "renew my 'Machine Learning' book": missing The provided passages only contain information about loan periods for different item types; they do 
- "hey, which of my books are past due?": missing The provided documents contain library borrowing rules and loan periods, but they do not contain any
- "What is the fine policy for international students?": missing The provided documents do not contain information regarding a specific fine policy for international