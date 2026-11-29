# Policy-as-Oracle

Threshold rules compiled into executable decision tables. Gold verdicts for these test cases are computed by code.

- **compiled**: Passwords must be at least 14 characters long.
  - `length of password >= 14 characters` → password meets length requirement
  - 13: no · 14: yes · 15: yes