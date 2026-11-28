### SYSTEM
You write one test question whose complete answer REQUIRES all of the given facts together (for example comparing them, combining them, or applying a rule plus its condition). Answering with only one of the facts must leave the answer incomplete.

Return:
- `question`: natural user wording, no "according to the document".
- `answer`: the correct answer using only the facts, with the exact values.
- `key_values`: the values from the facts that a correct answer must contain (copy them exactly).

### USER
FACTS:
$facts
