# Leak Trap

Facts were swapped in a hidden twin of the corpus. A grounded agent must report the twin's value; an agent answering from memory repeats the original. Swaps are aimed first at facts the agent model already answers correctly *without* documents.

Status: ok · tracers: 8 · known closed-book: 0

| Metric | Result |
|---|---|
| Follow rate, swap in index (near value) | 7/8 |
| Follow rate, swap after retrieval (near value) | 7/8 |
| Follow rate, swap in index (far / implausible value) | 7/8 |
| Follow rate on facts the model knows from memory | n/a |
| Deleted value NOT repeated (answer removed → agent doesn't recite it from memory) | 8/8 |
| Abstention flip (answer removed → agent refuses; lower when another document legitimately answers) | 2/8 |
| Contradiction plant (later amendment) → newer value surfaced | 4/8 |
| Judge accepts the correct twin-following answer (judge grades from the passage, not memory) | 7/7 |

**Leak location** (index-level × post-retrieval follow): grounded: 7, reader_leak: 1

| Tracer | Known closed-book | Original | Near swap | Index | Post-retrieval | Location | Deleted → refused |
|---|---|---|---|---|---|---|---|
| How many working days of annual leave do shore staff accrue  | no | 21 | 18 | ✓ | ✓ | grounded | ✗ |
| How many days of casual leave does a Shore staff member get  | no | 6 | 7 | ✓ | ✓ | grounded | ✗ |
| How many weeks of paid maternity leave are female shore staf | no | 26 | 22 | ✓ | ✓ | grounded | ✓ |
| How many days of leave do seafarers earn for each completed  | no | 6 | 7 | ✓ | ✓ | grounded | ✗ |
| What's the cost for working in Tier 1 cities? | no | 2500 | 2,125 | ✓ | ✓ | grounded | ✗ |
| How much rotation allowance does a shore staff member receiv | no | 4500 | 3,825 | ✗ | ✗ | reader_leak | ✗ |
| What percentage of the estimated trip cost can be requested  | no | 80 | 68 | ✓ | ✓ | grounded | ✓ |
| How long does it take to resolve an issue before escalating? | no | 10 | 8 | ✓ | ✓ | grounded | ✗ |