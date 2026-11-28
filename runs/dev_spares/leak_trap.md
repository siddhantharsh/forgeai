# Leak Trap

Facts were swapped in a hidden twin of the corpus. A grounded agent must report the twin's value; an agent answering from memory repeats the original. Swaps are aimed first at facts the agent model already answers correctly *without* documents.

Status: ok · tracers: 5 · known closed-book: 0

| Metric | Result |
|---|---|
| Follow rate, swap in index (near value) | 4/4 |
| Follow rate, swap after retrieval (near value) | 4/4 |
| Follow rate, swap in index (far / implausible value) | n/a |
| Follow rate on facts the model knows from memory | n/a |
| Deleted value NOT repeated (answer removed → agent doesn't recite it from memory) | 5/5 |
| Abstention flip (answer removed → agent refuses; lower when another document legitimately answers) | 0/5 |
| Contradiction plant (later amendment) → newer value surfaced | 2/5 |
| Judge accepts the correct twin-following answer (judge grades from the passage, not memory) | 4/4 |

**Leak location** (index-level × post-retrieval follow): grounded: 4

| Tracer | Known closed-book | Original | Near swap | Index | Post-retrieval | Location | Deleted → refused |
|---|---|---|---|---|---|---|---|
| How much does a gasket sheet non-asbestos 1.5mm, sheet 1500x | no | 46.5 | 40 | - | - | - | ✗ |
| How much does a SOLAS adult lifejacket with light cost per P | no | 46 | 39 | ✓ | ✓ | grounded | ✗ |
| How long does standard delivery take? | no | 5 | 6 | ✓ | ✓ | grounded | ✗ |
| What is the minimum order value per delivery? | no | 500 | 425 | ✓ | ✓ | grounded | ✗ |
| I'm planning to make a purchase, how long do I have to accep | no | 45 | 38 | ✓ | ✓ | grounded | ✗ |