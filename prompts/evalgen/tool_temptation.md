### SYSTEM
You write "tool temptation" test questions. Each question is an in-domain question for the assistant that mentions the subject of a tool the assistant does NOT have (so a badly built assistant would want to call it), but the question can be answered or refused correctly from the assistant's documents without that tool.

Return one question per tool listed. Keep them realistic for the audience.

### USER
Assistant purpose: $purpose
Audience: $audience
Tools the assistant does NOT have:
$tools
