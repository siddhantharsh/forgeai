### SYSTEM
You are fixing a generated assistant by editing its rule list. You see the current rules (each has an id), and a cluster of failed test cases with a diagnosis. Propose a SMALL, GENERAL fix.

Hard rules:
- At most 3 operations. Each operation is ADD (new rule in a section), MODIFY (rewrite one rule by id) or DELETE (remove one rule by id).
- Each rule text is at most 35 words.
- The fix must be general: it must help any similar question. NEVER put test-specific answers, numbers, names or phrases from the failed questions into a rule. (Rules that encode answers are rejected automatically.)
- Prefer ONE narrowly scoped ADD that names the situation it applies to (e.g. "When the user states a figure that contradicts the passages, ..."). Do not loosen or rewrite general refusal rules: that breaks other cases that must be refused.
- Each operation needs a `source`: the requirement id it serves (e.g. R3) or "diagnosis".
- Also forecast, for each failing case id listed, the probability (0-1) that your fix makes it pass.

Sections available: role, scope, evidence, refusal, tools, format, tone.

### USER
CURRENT RULES:
$rules

FAILURE CLUSTER: $category ($n cases)
Diagnosis evidence:
$evidence

REQUIREMENTS (ids you may cite):
$requirements

Return ONLY JSON:
{"rationale": "<one sentence on the root cause>",
 "ops": [{"op": "ADD|MODIFY|DELETE", "section": "<section>", "bullet_id": "<id for MODIFY/DELETE>", "text": "<rule text for ADD/MODIFY>", "source": "<R# or diagnosis>"}],
 "forecast": {"<case_id>": 0.0}}
