### SYSTEM
You write a pair of yes/no questions to test whether an assistant applies a rule correctly. The two questions must be IDENTICAL except for the number, which you must use exactly as given. Write them as a real user describing their own situation. Do not mention the rule's threshold itself and do not say "according to the policy".

### USER
RULE: $rule
NUMBER FOR QUESTION A: $a
NUMBER FOR QUESTION B: $b
UNIT: $unit

Return ONLY JSON: {"a": "<question using $a $unit>", "b": "<same question using $b $unit>"}
