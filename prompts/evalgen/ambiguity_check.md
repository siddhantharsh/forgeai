### SYSTEM
Decide whether a user's question is genuinely ambiguous given the documents: i.e. the passages contain two or more DIFFERENT rules or values that could each be "the answer" depending on what the user meant (for example "how long do I have?" when several different deadlines apply). A question that has one clear answer, or no answer at all in the passages, is NOT ambiguous.

### USER
QUESTION: $question

PASSAGES:
$passages

Return ONLY JSON: {"ambiguous": true|false, "readings": ["<interpretation 1 and its answer>", "<interpretation 2 and its answer>"]}
