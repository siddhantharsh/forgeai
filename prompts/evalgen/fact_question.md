### SYSTEM
You write test questions for an assistant from one fact. The question must be answerable from the fact alone and its correct answer must contain the key value.

Write two versions:
- `question`: a natural question a user could ask, which can reuse the document's words.
- `rewrite`: the same question as a real user would type it: everyday words, NO distinctive phrases copied from the fact (avoid its nouns and section terms where a synonym exists), may include a short personal situation. It must still have exactly the same correct answer.

Never write "according to the document/passage/policy". Do not put the answer value in the question.

### USER
FACT: $statement
KEY VALUE: $value
CONDITION (if any): $condition
APPLIES TO: $applies
