# Sister Ship: what a default factory would have shipped and claimed

Same documents, tools and retrieval; a generic prompt; no compiled refusal rules; no runtime guards; evaluated the default way (an LLM judge on document-generated questions). Then the same agent was put through ForgeAI's controls.

| | Default factory (Sister Ship) | ForgeAI agent |
|---|---|---|
| Score it would report (LLM judge on its own doc questions) | 12/18 | n/a: not used as evidence |
| Score under ForgeAI's controlled eval (all cases) | 26/38 | 27/38 |
| Refusal cases handled | 2/7 | 5/7 |
| Follows swapped facts (Leak Trap) | 2/3 | 7/7 |
| Claims citing passages that were never retrieved | 6 | 0 (enforced at runtime) |

_This compares ForgeAI with a stripped-down copy of itself, not with any other system._