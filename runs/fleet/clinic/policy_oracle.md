# Policy-as-Oracle

Threshold rules compiled into executable decision tables. Gold verdicts for these test cases are computed by code.

- **compiled**: Appointments must be cancelled at least 24 hours in advance.
  - `hours before appointment >= 24 hours` → appointment is cancelled
  - 23: no · 24: yes · 25: yes