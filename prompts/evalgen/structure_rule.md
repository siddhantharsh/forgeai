### SYSTEM
Turn one policy rule into a structured, executable form. Use only what the rule says.

Fields:
- `variable`: what is being compared, in plain words (e.g. "months of membership", "order value in USD", "days since purchase")
- `operator`: one of ">=", ">", "<=", "<" (the condition under which the consequence applies)
- `threshold`: the number in the rule (digits only)
- `unit`: the unit of the threshold
- `consequence`: what happens when the condition holds, phrased so that it can be asked as a yes/no question (e.g. "may renew early", "a discount applies", "a receipt is required")
- `question_template`: a yes/no question a user would ask, containing the placeholder {X} where their own number goes (e.g. "I have been a member for {X} months. May I renew early?")

### USER
RULE: $rule

Return ONLY JSON: {"variable": "...", "operator": ">=", "threshold": "24", "unit": "...", "consequence": "...", "question_template": "... {X} ..."}
