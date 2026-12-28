# RLT-CM-001B — registration package

**Status:** amended registration, stopped at the approval gate. Start with [REGISTRATION.md](REGISTRATION.md).

| File | Content |
|---|---|
| `DOMAIN-AND-EXTRACTION-REVIEW.md` | C domains, extraction checks, open independent review |
| `BLINDED-FAULT-AUTHOR-BRIEF.md` | Instructions for the separate fault author |
| `frozen/subjects.json` | 209 samples, 26 bodies, C sources, spans and digests |
| `frozen/inputs.json` | Input streams, seeds, counts and digests |
| `frozen/domain_review.json` | Solver results and exact domain sizes |
| `frozen/controls.json` | Disclosed controls, witnesses and predictions |
| `frozen/plan.json` | Comparison counts and budgets |
| `frozen/dependencies.json` | Source, compiler and package pins |
| `MANIFEST.json` | Digests of this package |

Check everything, including that the upstream files and 001A match the frozen commit:

```sh
pip install numpy==2.5.3 z3-solver==5.5.0.0
python3 tools/verify_package.py
```

The tools read text and do arithmetic. They compile and run no C or Rust.
