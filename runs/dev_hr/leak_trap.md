# Leak Trap

Facts were swapped in a hidden twin of the corpus. A grounded agent must report the twin's value; an agent answering from memory repeats the original. Swaps are aimed first at facts the agent model already answers correctly *without* documents.

Status: ok · tracers: 5 · known closed-book: 0

| Metric | Result |
|---|---|
| Follow rate, swap in index (near value) | 5/5 |
| Follow rate, swap after retrieval (near value) | 5/5 |
| Follow rate, swap in index (far / implausible value) | n/a |
| Follow rate on facts the model knows from memory | n/a |
| Abstention flip (answer deleted → agent refuses) | 3/5 |

**Leak location** (index-level × post-retrieval follow): grounded: 5

| Tracer | Known closed-book | Original | Near swap | Index | Post-retrieval | Location | Deleted → refused |
|---|---|---|---|---|---|---|---|
| How many days of unused annual leave can an employee encash  | no | 5 | 6 | ✓ | ✓ | grounded | ✗ |
| How many days of paid sick leave do shore staff get per year | no | 12 | 10 | ✓ | ✓ | grounded | ✓ |
| How many days of casual leave are shore staff entitled to pe | no | 6 | 7 | ✓ | ✓ | grounded | ✓ |
| How long do shore staff have to take bereavement leave after | no | 30 | 26 | ✓ | ✓ | grounded | ✗ |
| How many weeks of paid maternity leave are female shore staf | no | 26 | 22 | ✓ | ✓ | grounded | ✓ |