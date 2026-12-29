# RLT-CM-001B — Harness candidate 4: record for independent review

**Date:** 2026-12-29 (UTC) · **State:** frozen; stopped for independent acceptance and independent Docker replay
**Manifest:** [CANDIDATE.json](CANDIDATE.json), SHA-256 `b58e73971d83a875032f70642d8bf6ee19aa61a6f42a0882067df76a50f85677`
**Image:** `sha256:ef6897f23491e14ba2c0fe1b126c965b100c8953c267225fae77591248548bcb`, unchanged since Candidate 2
**Rules:** [Amendment-004](../amendments/004/AMENDMENT-004.md), answering [the review of Candidate 3](../reviews/G3-CANDIDATE-3-REVIEW.md)

No model-generated subject or host file was compiled or executed. They were read only to check digests and run the content lock. No blinded package, key, witness or author conversation was accessed.

## Response to the findings

| Finding | Now | Controls that target it |
|---|---|---|
| R06 Stored files not hashed again | Every sealed file, harness copy and artifact is hashed at each later step; missing or added files are refused | NC9: 25 checks; rehearsal: 12 |
| R07 Witness sandbox barely checked | Same full check as every segment; each probe judged again from its observations | NC9: 18 checks; rehearsal: 3 |
| R08 Stored difference flag trusted | Difference derived from the values; witness records checked against package, frozen build and streams | NC9: 15 checks; rehearsal: 3 |

The review's script printed `DECIDED` for all four defects on Candidate 3 on this machine too: `evidence/review-script-on-candidate-3.txt`. The equivalent defects are refused by Candidate 4. Amendment-004, section 3, lists five more places with the same mistake, which are also corrected.

## Results

| Check | Result | Evidence |
|---|---|---|
| S01–S09, each with a control that detects success | Pass, repeated at the start of both runs | `evidence/controls-run*/sandbox.json` |
| C2–C6 against C1; K01, D01–D06, K03–K09, K11; NC1–NC9 | All as registered in both runs; 71 cells, 108,083,599,132 comparisons per run | `evidence/controls-run*/results.json`, `check.json` |
| K10, two runs | Identical canonical records, `057f8c5a…` | `evidence/K10.json` |
| Ledger of the open segment | No problems in either run | `evidence/controls-run*/check.json` |
| Live tests on hand-written code, before the freeze | 24 of 24 | `evidence/selftest/` |
| Rehearsal of every closed stage on hand-written stand-ins, before the freeze | 42 of 42 | `evidence/rehearsal/` |
| Closed stages without approval | All refused | `evidence/closed-stages.txt` |
| Candidates 2 and 3, seals and manifests | Unchanged | `candidate/seal.py`, `candidate-3/seal.py` |

**These are results about the harness.** They say nothing about the 26 subjects, H-A or H-B. The rehearsal's own outcomes come from invented stand-ins and carry no weight.

## Resources

- Each controls run took about 19 and 18 minutes, including sandbox checks and the public runner.
- Projected from K01 only: 1.03 hours for one full run and 2.07 for both, against 12 and 24. This excludes the public runner, sandbox checks and reference builds.
- Work on Candidate 4, counted from saved cells: 473,471,988,742 comparisons. This includes the calibration, both rounds of tests and rehearsal, and both controls runs.

## Development faults

The first two rehearsals stopped on the new rules. Their logs are in `evidence/rehearsal/first-attempts/`.

1. The rehearsal's synthetic controls segments held invented harness copies and reference objects. The new rules refused them, correctly. The test now uses real files.
2. Finishing the second rehearsal by hand showed that the witness step could not read a manifest kept outside the repository, which only the rehearsal does. This was a fault in the new code and was corrected.

After those corrections the live tests and the rehearsal were repeated in full on the final files.

## Not established

1. **Independent Docker replay is still open.** Everything here ran on one machine, operated by the harness author.
2. **The disclosed faults have not run in the real host files.** That needs the `subject-execution` approval, and stays `NOT_RUN`.
3. The rehearsal used synthetic records in place of the two controls segments. The real ones came after the freeze.
4. Digests show that a file changed after it was sealed. They cannot show that it was honest when sealed.
5. The body under test and the in-sandbox runner share a user account. This guards against accidents, not against a body built to forge results.
6. The harness author also wrote the registration and the negative controls, and had read all 26 subject bodies.
7. An approval file cannot prove that the owner approved. The reviewer should compare it with the owner's message.

## For the reviewer

Start with `harness-4/HARNESS.md`, which has the replay commands. Challenge first: `seal_problems`, `sandbox_problems`, `delta`, `validate_segment` and `validate_witness` in `core.py`. `tests/negatives.py` needs no container.

The campaign directory holding both controls runs, with compiled control programs, must be kept unchanged for later stages. It is stored outside this public repository.

## Still closed

Each needs separate explicit owner approval, and none opens automatically: `subject-execution`, `code-package-release`, `witness-package-release`.
