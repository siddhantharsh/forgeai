# Policy-as-Oracle

Threshold rules compiled into executable decision tables. Gold verdicts for these test cases are computed by code.

- **compiled**: Undergraduate students may borrow up to 10 items at a time.
  - `number of items borrowed <= 10 ` → may borrow up to 10 items at a time
  - 9: yes · 10: yes · 11: no
- **rejected: structured form disagrees with the clause**: Postgraduate students may borrow up to 20 items at a time.
- **rejected: structured form disagrees with the clause**: Alumni members may borrow up to 4 items and may not borrow short-loan items.
- **rejected: structured form disagrees with the clause**: An item may be renewed up to 3 times unless another member has reserved it.