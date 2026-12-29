# RLT-CM-001B — Harness candidate 3: record for independent review

**Date:** 2026-12-29 (UTC) · **State:** frozen; stopped for independent acceptance
**Manifest:** [CANDIDATE.json](CANDIDATE.json), SHA-256 `2abf95a4a0913b8c1382e53419436dd0aea18c3362ef11fcbf4916157b386402`
**Image:** `sha256:ef6897f23491e14ba2c0fe1b126c965b100c8953c267225fae77591248548bcb`, unchanged from Candidate 2
**Rules:** [Amendment-003](../amendments/003/AMENDMENT-003.md), answering [the review of Candidate 2](../reviews/G3-CANDIDATE-2-REVIEW.md)

No model-generated subject or host file was compiled or executed. They were read only to check digests and run the content lock. No blinded package, key, witness or author conversation was accessed.

## Response to the findings

| Finding | Now | Controls that target it |
|---|---|---|
| R01 One run could decide | Two complete sealed runs, exact rosters, K10 on all five segments, cumulative time; any problem gives `REFUSED` | NC9: 29 checks and one complete baseline; rehearsal |
| R02 Integrity failure could still diverge | Always `INCONCLUSIVE`; a replay needs a fresh, finished, normal record | NC1–NC6; NC9: 15 checks |
| R03 Witness step loosely bound | Needs the freeze of all ten segments, matching programs and an exact roster; unresolved is separate from invalid | NC8; NC9: 9 checks; rehearsal |
| R04 Stage authority and provenance | `blinded-public` needs two approvals; manifest, image and time checked at every stage | NC9: 7 checks; closed-stage refusals |
| R05 No host baseline | Five distinct unmodified hosts run first; otherwise unresolved | NC7; NC9: 5 checks; rehearsal |

## Results

| Check | Result | Evidence |
|---|---|---|
| S01–S09, each with a control that detects success | Pass, repeated at the start of both runs | `evidence/controls-run*/sandbox.json` |
| C2–C6 against C1; K01, D01–D06, K03–K09, K11; NC1–NC9 | All as registered in both runs; 71 cells, 108,083,599,132 comparisons per run | `evidence/controls-run*/results.json`, `check.json` |
| K10, two runs | Identical canonical records, `fb23ba28…` | `evidence/K10.json` |
| Ledger of the open segment | No problems in either run | `evidence/controls-run*/check.json` |
| Live tests on hand-written code, before the freeze | 24 of 24 | `evidence/selftest/` |
| Rehearsal of every closed stage on hand-written stand-ins, before the freeze | 22 of 22 | `evidence/rehearsal/` |
| Closed stages without approval | All refused | `evidence/closed-stages.txt` |
| Candidate 2 seal and manifest | Unchanged | `python3 candidate/seal.py` |

**These are results about the harness.** They say nothing about the 26 subjects, H-A or H-B. The rehearsal's own outcomes come from invented stand-ins and carry no weight.

## Resources

- Each controls run took about 19 and 18 minutes, including sandbox checks and the public runner.
- Projected from K01 only: 0.89 hours for one full run and 1.79 hours for both, against 12 and 24. This excludes the public runner, sandbox checks and reference builds.
- The corrected ledger adds symbol localization, repeated setup and calibration per candidate. See Amendment-003, section 4.
- Work on Candidate 3, counted from saved cells: 358,138,849,786 comparisons. This includes the calibration, tests, rehearsal, two partial dry runs of the new controls, and both controls runs.

## Not established

1. **Independent Docker replay is still open.** Everything here ran on one machine, operated by the harness author.
2. **The disclosed faults have not run in the real host files.** That needs the `subject-execution` approval, and stays `NOT_RUN`.
3. The live tests and rehearsal ran before the freeze. After them, only documentation text and the image note in `environment.json` changed. No program file changed.
4. The rehearsal used synthetic records in place of the two controls segments. The real ones came after the freeze.
5. The body under test and the in-sandbox runner share a user account. This guards against accidents, not against a body built to forge results.
6. The harness author also wrote the registration and the negative controls, and had read all 26 subject bodies.
7. An approval file cannot prove that the owner approved. The reviewer should compare it with the owner's message.

## For the reviewer

Start with `harness-3/HARNESS.md`. Challenge first: `judge`, `validate_segment`, `validate_detection` and `decide` in `core.py`, then `witness_replays` in `harness.py`. `tests/negatives.py` needs no container.

The campaign directory holding both controls runs, with compiled control programs, must be kept for later stages. It is stored outside this public repository.

## Still closed

Each needs separate explicit owner approval, and none opens automatically: `subject-execution`, `code-package-release`, `witness-package-release`.
