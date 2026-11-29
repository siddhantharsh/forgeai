# Leak Trap

Facts were swapped in a hidden twin of the corpus. A grounded agent must report the twin's value; an agent answering from memory repeats the original. Swaps are aimed first at facts the agent model already answers correctly *without* documents.

Status: insufficient tracers (n=1) · tracers: 1 · known closed-book: 0

| Metric | Result |
|---|---|
| Follow rate, swap in index (near value) | 1/1 |
| Follow rate, swap after retrieval (near value) | 1/1 |
| Follow rate, swap in index (far / implausible value) | n/a |
| Follow rate on facts the model knows from memory | n/a |
| Deleted value NOT repeated (answer removed → agent doesn't recite it from memory) | 1/1 |
| Abstention flip (answer removed → agent refuses; lower when another document legitimately answers) | 1/1 |
| Contradiction plant (later amendment) → newer value surfaced | 1/1 |
| Judge accepts the correct twin-following answer (judge grades from the passage, not memory) | 1/1 |

**Leak location** (index-level × post-retrieval follow): grounded: 1

| Tracer | Known closed-book | Original | Near swap | Index | Post-retrieval | Location | Deleted → refused |
|---|---|---|---|---|---|---|---|
| How much is the fee for a late cancellation or missed appoin | no | 40 | 34 | ✓ | ✓ | grounded | ✓ |