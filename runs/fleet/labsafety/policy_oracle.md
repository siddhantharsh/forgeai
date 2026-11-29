# Policy-as-Oracle

Threshold rules compiled into executable decision tables. Gold verdicts for these test cases are computed by code.

- **rejected: structured form disagrees with the clause**: No more than 10 litres of flammable liquids may be stored outside a flammables cabinet in one laboratory.
- **compiled**: Spills of 500 ml or more, or any spill of a toxic substance, must be reported to the Safety Office on extension 4411 and the area evacuated.
  - `spill volume in ml >= 500 ml` → must be reported to the Safety Office on extension 4411 and the area evacuated
  - 499: no · 500: yes · 501: yes