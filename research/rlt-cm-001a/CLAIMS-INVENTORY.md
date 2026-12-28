# RLT-CM-001A — Claims inventory

Statuses:

- **REPRODUCED** — recomputed from committed raw results. This confirms the arithmetic; the model runs themselves were not repeated.
- **SUPPORTED** — consistent with the repository within the stated scope.
- **QUALIFIED** — holds, with a material condition recorded here.
- **DISCREPANT** — repository evidence differs from the published wording.
- **UNASSESSED** — outside this intake, or lacking public evidence.

| ID | Published claim | Location | Status | Evidence |
|---|---|---|---|---|
| C01 | 131 tests isolate 46 features | §II, Table I | SUPPORTED | Discovery returns 131 tests and 46 primary features. Two of the 131 are identical apart from the comment (`lvalue_array_fun_c3`, `lvalue_array_fun_c3_b`). |
| C02 | Tests are well-formed, have fully defined behavior, and compile and execute successfully | §II-A | DISCREPANT | Gap analysis D3 and D4: four references have undefined behavior; 16 exit nonzero, abort or run forever; nine are rejected by GCC 13 `-pedantic-errors` for ISO constraint or extension reasons and one more is rejected by GCC in every mode. |
| C03 | Correctness means the same observable behavior, including output and exit status | §II-B | QUALIFIED | One execution on one fixed state. Stdout is compared by similarity above 0.9. |
| C04 | Every passing translation contains no compiler-detected unsafe construct | §III | SUPPORTED | The runner passes `-F unsafe_code` directly to `rustc`. The paper describes this as `RUSTFLAGS`, a Cargo variable; the implemented form is effective. |
| C05 | Mean success ranges from 4.0% to 87.2% | Abstract, Table II | REPRODUCED | All 24 model–temperature values match. |
| C06 | Table III feature support | §III | REPRODUCED | All 46 rows match as a multiset of 12-model rows. |
| C07 | 30 features are covered by more than half the models, 16 by six or fewer | §III-B | REPRODUCED | 30 and 16. |
| C08 | `stmt.return` is covered by two of twelve models | §III-B | QUALIFIED | The count reproduces. The single test, C11 §6.8.6.4 Example 1, also depends on overlapping union members. In the compiler logs, failures are dominated by union-field and move errors (E0740, E0507), so the row measures union translation at least as much as `return`. |
| C09 | At temperature 0.2, one test is passed by all models and six by none | §III-A | REPRODUCED | `size_of_2`; the six are listed under D5. |
| C10 | For those six tests no model provides a correct translation | §III-B | QUALIFIED | Each of the six has a reference-side or detector-side explanation that competes with "the feature is hard to translate" (D5). |
| C11 | Every model fails at least 8 of 131 tests | §III-A | QUALIFIED | The count reproduces (minimum 8, GPT-5.2-Codex). One of those tests rejects every possible candidate (D5). |
| C12 | Temperature changes a model's score by at most 2.4 points | §III-A | REPRODUCED | Maximum 2.4, DeepSeek V3.2. |
| C13 | Stub detection removes semantically incomplete translations | App. A-C | QUALIFIED | 28 accepted translations have a `main` containing only a constant exit (D2). The detector is private, so its error rates are open. |
| C14 | Table V: compile and stub rates | App. B-C | REPRODUCED | All values match. |
| C15 | A zero rate on any of three constituent tests coincides with zero on the combined program | §IV, Table IV | REPRODUCED, scope limited | Table IV matches. The evidence is one feature triple, two related programs and twelve models. The combined programs reuse the constituents' checks, so some association is expected by construction. |
| C16 | Feature tests **may** predict reliability | Title, abstract, §IV | UNASSESSED | The paper presents this as preliminary. Testing it needs many independently chosen programs. |
| C17 | The framework is publicly available | §I | QUALIFIED | Tests, runner and results are public. The stub detector is withheld and replaced by a function that always returns false, so the full acceptance rule cannot be rerun. |

## Provenance notes

- The two main runs are dated 6 and 10 May 2026; the public runner received its last substantive update on 11 May. The result schema has no field for runner commit or compiler version, so the exact code behind each run is unrecorded.
- The published prompt says "C program". The committed prompt says "C++ program", and the user message says "C/C++ code". Which wording the runs used is unrecorded.
