# RLT-CM-001B — Harness candidate 2: record for independent review

**Date:** 2026-12-28 · **State:** frozen; stopped for independent review
**Manifest:** [CANDIDATE.json](CANDIDATE.json), SHA-256 `0d2c88505bf5984ac742979f19fdd10ce2bed626b1decf294b3bacb3eb06e062`
**Image:** `sha256:ef6897f23491e14ba2c0fe1b126c965b100c8953c267225fae77591248548bcb`

No model-generated subject or host translation was compiled or executed. Their files were read to check digests and to run the content lock. No blinded package, key, witness or author conversation was accessed.

## Results

| Check | Result | Evidence |
|---|---|---|
| S01–S09, each with a control that detects success | Pass, repeated at the start of both runs | `evidence/controls-run*/sandbox.json` |
| C2–C6 against C1, all six functions | Equal on every registered input; sanitizers silent | `evidence/controls-run*/results.json` |
| K01, D01–D06, K03–K05, K08, K11 under R1 and R2 | All as registered | same |
| K06 missing comparison; K06b same count, one repeated | Both refused as `INCOMPLETE_COUNT` | same |
| K07 changed byte in subject, C file, stream | All three refused before compilation | same |
| K09 empty program | The same 114 of 131 tests accepted as in 001A | same |
| K10 two clean runs | Identical canonical results | `evidence/K10.json` |
| Ledger for open stages | Every difference tied to a named cell | `evidence/controls-run*/ledger.json` |
| Harness tests on hand-written code | 36 of 36 | `evidence/selftest/` |
| Closed stages without approval | All five refused | `evidence/closed-stages.txt` |

**These are results about the harness.** They say nothing yet about the 26 subjects, H-A or H-B.

## Gate preparation

| Gate | State |
|---|---|
| G3 Harness candidate frozen | Prepared; awaiting independent acceptance |
| G4 Image digest and dependency entries | All entries listed as open are recorded in `harness/environment.json` |
| G5 Sandbox verified | Passed here; must pass again at the start of every later segment |

## Feasibility, from K01 only

Projected time is 0.89 hours for one full run and 1.77 hours for both, against limits of 12 and 24 hours. The slowest cell needs about 52 seconds of its 60 minutes. The projection prices every stage at full count. It excludes the public runner, sandbox checks and reference build, and cannot predict the speed of unseen faults. Each open-controls run actually took about 16.5 minutes, including those excluded steps.

## Deviations and corrections

1. **Candidate 1 failed and was replaced.** `f1` is not `static` in the C source, so two C builds could not be linked together. All five `f1` oracle cells ended as `INCOMPLETE_TOOL`, as the rules require. Candidate 2 hides the duplicate symbol after compilation; the C text is unchanged. Three tests were added. Candidate 1's manifest and full failed run are kept.
2. **Two items are missing from Amendment-002's ledger.** Each run has 36 symbol-hiding steps, which compile nothing. K01 calibration ran twice, once per candidate, where the ledger says once. Comparison totals for the two registered runs are unaffected.
3. **Early sandbox attempts failed** and led to stricter settings, described in Amendment-002. The first failed record is kept; the second attempt stopped before writing one.
4. **One field is withheld from the public sandbox records:** the process names of the host machine, listed by the S05 control. Each copy states the original's digest.
5. All development, calibration and control work so far used 377,546,961,207 comparisons, counted from saved cells. The 1-second link checks in the tests are outside that figure.

## For the reviewer

- Rebuild the image with `harness/image/build.sh`. It gave this digest in three builds on one machine, including one from a fresh download. Another machine has not been tried.
- Challenge first: the verdict rules in `core.py`, the loop in `driver.c`, the panic bridge, and the content lock.
- The harness author also wrote the registration and had read all 26 subject bodies.
- The harness and the body under test share a user account inside the sandbox. This guards against accidents, and gives no protection against a body built to forge results.
- The hand-written hosts used to test the public path are not benchmark translations. Their detection results carry no weight.

## Still closed

Each needs separate explicit owner approval, and none opens automatically: `subject-execution`, `code-package-release`, `witness-package-release`.
