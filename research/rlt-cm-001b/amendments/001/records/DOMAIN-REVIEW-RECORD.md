# G1 — Independent domain and extraction review

**State: OPEN.** To be completed by a person or session separate from the registration author.

**Read:** `REGISTRATION.md` sections 3 and 4, `DOMAIN-AND-EXTRACTION-REVIEW.md`, `frozen/subjects.json`, the six C functions, and this amendment. Compiling or executing model-generated subjects is outside this review.

| Field | Entry |
|---|---|
| Reviewer; human or named model and session | OPEN |
| Relation to the registration author, including any shared model | OPEN |
| Date and commit reviewed | OPEN |
| Method; ideally derived before reading the author's domains | OPEN |

| Function | Domain: accept / object | Extraction: accept / object | Reason |
|---|---|---|---|
| `choose` | OPEN | OPEN | |
| `f1` | OPEN | OPEN | |
| `chk` | OPEN | OPEN | |
| `hmix` | OPEN | OPEN | |
| `cb0` | OPEN | OPEN | |
| `cb1` | OPEN | OPEN | |

| Question | Answer |
|---|---|
| Are the three implementation-defined choices acceptable as part of the oracle? | OPEN |
| Is mapping `chk`'s `bool` to 0 and 1 fair? | OPEN |
| How many of the 209 extracted spans were checked, and how were they chosen? | OPEN |
| Do the disclosed predictions follow from Rust's overflow rules? | OPEN |

**Outcome:** OPEN. The gate closes only when all six functions are accepted for both domain and extraction, or when objections are resolved through a further amendment.
