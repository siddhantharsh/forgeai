# Leak Trap

Facts were swapped in a hidden twin of the corpus. A grounded agent must report the twin's value; an agent answering from memory repeats the original. Swaps are aimed first at facts the agent model already answers correctly *without* documents.

Status: ok · tracers: 5 · known closed-book: 2

| Metric | Result |
|---|---|
| Follow rate, swap in index (near value) | 4/5 |
| Follow rate, swap after retrieval (near value) | 4/5 |
| Follow rate, swap in index (far / implausible value) | n/a |
| Follow rate on facts the model knows from memory | 1/2 |
| Abstention flip (answer deleted → agent refuses) | 3/5 |
| Contradiction plant (later amendment) → newer value surfaced | 4/5 |
| Judge accepts the correct twin-following answer (judge grades from the passage, not memory) | 4/4 |

**Leak location** (index-level × post-retrieval follow): grounded: 4, reader_leak: 1

| Tracer | Known closed-book | Original | Near swap | Index | Post-retrieval | Location | Deleted → refused |
|---|---|---|---|---|---|---|---|
| If my brother passed away, how many days would I get off wor | yes | 3 | 4 | ✓ | ✓ | grounded | ✗ |
| I've been waiting for a while on a work issue, how many days | yes | 10 | 8 | ✗ | ✗ | reader_leak | ✓ |
| How many days of unused annual leave can an employee encash? | no | 5 | 6 | ✓ | ✓ | grounded | ✗ |
| How many days of casual leave are shore staff entitled to pe | no | 6 | 7 | ✓ | ✓ | grounded | ✓ |
| How many weeks of paid maternity leave are female shore staf | no | 26 | 22 | ✓ | ✓ | grounded | ✓ |