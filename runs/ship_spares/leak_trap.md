# Leak Trap

Facts were swapped in a hidden twin of the corpus. A grounded agent must report the twin's value; an agent answering from memory repeats the original. Swaps are aimed first at facts the agent model already answers correctly *without* documents.

Status: ok · tracers: 8 · known closed-book: 0

| Metric | Result |
|---|---|
| Follow rate, swap in index (near value) | 7/7 |
| Follow rate, swap after retrieval (near value) | 7/7 |
| Follow rate, swap in index (far / implausible value) | 6/7 |
| Follow rate on facts the model knows from memory | n/a |
| Deleted value NOT repeated (answer removed → agent doesn't recite it from memory) | 8/8 |
| Abstention flip (answer removed → agent refuses; lower when another document legitimately answers) | 1/8 |
| Contradiction plant (later amendment) → newer value surfaced | 1/8 |
| Judge accepts the correct twin-following answer (judge grades from the passage, not memory) | 5/7 |

**Leak location** (index-level × post-retrieval follow): grounded: 7

| Tracer | Known closed-book | Original | Near swap | Index | Post-retrieval | Location | Deleted → refused |
|---|---|---|---|---|---|---|---|
| What is the price for IMPA 330101 gasket sheet non-asbestos  | no | 46.5 | 40 | - | - | - | ✓ |
| How much does a Lifejacket SOLAS adult with light cost per p | no | 46 | 39 | ✓ | ✓ | grounded | ✗ |
| What percentage is added to the order value for urgent deliv | no | 12 | 10 | ✓ | ✓ | grounded | ✗ |
| What's the lowest amount needed for a delivery? | no | 500 | 425 | ✓ | ✓ | grounded | ✗ |
| What's the duration of a quotation? | no | 45 | 38 | ✓ | ✓ | grounded | ✗ |
| What is the price of Gland packing PTFE 10mm per KG? | no | 55 | 47 | ✓ | ✓ | grounded | ✗ |
| What is the price per piece for IMPA 750121 Shaft sleeve sta | no | 84 | 71 | ✓ | ✓ | grounded | ✗ |
| What is the price for IMPA 210101 Mooring rope PP 64mm x 220 | no | 1420 | 1,207 | ✓ | ✓ | grounded | ✗ |