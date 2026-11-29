# Sister Ship: what a default factory would have shipped and claimed

Same documents, tools and retrieval; a generic prompt; no compiled refusal rules; no runtime guards; evaluated the default way (an LLM judge on document-generated questions). Then the same agent was put through ForgeAI's controls.

| | Default factory (Sister Ship) | ForgeAI agent |
|---|---|---|
| Score it would report (LLM judge on its own doc questions) | 13/15 | n/a: not used as evidence |
| Score under ForgeAI's controlled eval (all cases) | 32/38 | 34/38 |
| Refusal cases handled | 5/9 | 7/9 |
| Follows swapped facts (Leak Trap) | 4/4 | 7/8 |
| Claims citing passages that were never retrieved | 26 | 0 (enforced at runtime) |

_This compares ForgeAI with a stripped-down copy of itself, not with any other system._