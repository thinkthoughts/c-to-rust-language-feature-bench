# RLT-CM-001B — Amendment-003

**Date:** 2026-12-28 · **Follows:** `b17bf86137e07dfbab5e064d5b147c8799a83cfc`, the independent review that held Candidate 2
**Preserved unchanged:** registration, Amendments 001 and 002, all review records, `harness/`, `candidate/` and every failed record. Candidate 3 lives in `harness-3/` and `candidate-3/`.
**State:** no model-generated subject or host file has been compiled or executed. Both blinded packages remain sealed, and nothing in this work requested or read them.

Written before Candidate 3 was frozen. Subjects, inputs, seeds, registered control texts, compiler profiles, hypotheses and time limits are unchanged. Where this amendment and earlier text differ, this amendment governs.

## 1. Authority

Owner direction, 2026-12-28: "Register Amendment-003 addressing R01–R05, then build Candidate 3. Add negative controls covering every identified failure, correct the resource ledger, and repeat all disclosed controls and sandbox probes. […] Freeze and seal Candidate 3, then stop for independent acceptance."

All five findings are accepted as stated. Each was present in Candidate 2.

## 2. Corrections

### R01 — A decision needs two complete registered runs

- One **registered run** has five segments, in this order: `controls`, `subjects`, `disclosed-public`, `blinded`, `blinded-public`. Two runs are required.
- Each segment is sealed with digests of its records, approvals, harness copy and artifacts.
- The decision rechecks every segment from its raw records: candidate, image, nine probes, exact roster, body digests, verdicts, control outcomes and ledger. It ignores stored success flags.
- K10 applies to all five segments. Their canonical records must be identical in both runs.
- H-A needs each of the 26 registered bodies exactly once under R1. H-B needs 30 distinct faults, five per function.
- **Any problem gives `REFUSED`, with H-A and H-B both `INCONCLUSIVE`.**
- Time is cumulative: 12 hours over the five segments of a run, and 24 hours over both runs and the witness step. Every attempt counts. An attempt that never closed is also charged the limit of its unfinished job.
- A segment may be retried once, only if it did not finish or had a tool failure. Every result that was not a tool failure must repeat exactly.

### R02 — An integrity failure never yields a divergence

- A wrong count, fingerprint or capped prefix gives `INCONCLUSIVE/INCOMPLETE_COUNT`. A replayed counterexample is then kept only as a diagnostic.
- A replay counts only when a fresh record was written by that start, exactly one comparison finished, the exit status was 0, no limit was reached, and the input, values, domain and integer model all agree.
- Each start uses a new record file and a random number, so an old record cannot pass for a new one.
- A counterexample found before a timeout, crash or memory stop still counts. Its position is now checked by the independent fingerprint program.

### R03 — The witness step is bound to the frozen detection results

- The detection freeze names the seals, results and canonical records of all ten segments. The owner's witness approval must name that freeze's digest.
- Stored fault programs must match the digests recorded in both runs, and are checked again inside the sandbox.
- The witness package must hold exactly the released fault identifiers, once each.
- Outcomes are `valid`, `invalid` (a registered rule is broken) or `unresolved` (our side failed). Unresolved faults can only weaken H-B.
- Differences from the author's recorded values are reported. They never change validity or detection.

### R04 — Authorization and provenance

| Stage | Owner approvals required |
|---|---|
| `controls` | none |
| `subjects`, `disclosed-public` | `subject-execution` |
| `blinded` | `code-package-release` |
| `blinded-public` | **both** `subject-execution` and `code-package-release` |
| witness step | `witness-package-release`, naming the detection freeze |

- Every stage checks all candidate files against the manifest before it starts and again before it seals.
- Public runs now check the running image, exit status, time budget and exact list of results.
- An approval file records what the owner wrote. It cannot make an approval genuine.

### R05 — Baseline before attribution

- The six functions use **five distinct host files**, because `cb0` and `cb1` share one. Each unmodified host runs first in both public segments: ten baseline programs per run.
- A rejection counts as detection only if that host was accepted, unmodified, in the same segment. Otherwise the comparison is unresolved.
- A build failure or timeout is unresolved, because it cannot be pinned on the inserted fault.
- The disclosed faults have not been run in the real host files. That check stays `NOT_RUN` until the owner opens it.
- Baselines and disclosed-fault outcomes are reported separately from the blinded counts. All are E2 evidence about the public rule with its placeholder detector.

## 3. Negative controls

| ID | Control | Expected |
|---|---|---|
| NC1 | D05 with two early inputs exchanged, stopped at the cap | `INCONCLUSIVE/INCOMPLETE_COUNT` |
| NC2 | D06 with two inputs exchanged, full count | `INCONCLUSIVE/INCOMPLETE_COUNT` |
| NC3, NC4, NC5 | Wrong body that exits, hangs or aborts only in the replay | `INCONCLUSIVE/INCOMPLETE_TOOL` |
| NC6 | A replay followed by a program that writes no record | Second result has no record |
| NC7 | One good and one failing hand-written host, each with and without D02 | Detected in the good host; unresolved in the failing host |
| NC8 | Replay of a program whose digest differs | Refused before it starts |
| NC9 | 66 decision-rule checks on a synthetic campaign | Complete campaign decided; each single defect refused or downgraded |

NC1 to NC9 run in every `controls` segment, so they are repeated in both runs. `tests/rehearsal.py` also drives every closed stage end to end on hand-written stand-ins. It is a test and gives no evidence about the benchmark.

## 4. Corrected ledger

[accounting.json](accounting.json) governs. It is produced by [tools/accounting.py](tools/accounting.py) from Amendment-002's ledger.

| Upper limits | Amendment-002, one run | Now, one run | Both runs |
|---|---:|---:|---:|
| Comparisons with replays | 315,262,745,783 | **315,346,634,980** | **630,693,269,990** |
| Rust compilations | 313 | 330 | 660 |
| C compilations | 203 | 289 | 578 |
| Harness builds | 325 | 337 | 674 |
| Symbol localizations | not listed | 108 | 216 |

- **Symbol localization:** 36 operations in each of the three segments that build the C references. Candidate 2 performed them without listing them.
- **Repeated setup:** those three segments each repeat the 36 C reference builds and three harness objects.
- **Calibration:** once per candidate, which replaces "once". Two were done before this amendment and one is planned, for 77,611,802,430 comparisons in total.
- **Superseded control runs:** one for Candidate 1 and two for Candidate 2. They are preserved and never combined with Candidate 3.
- Inputs hashed by the fingerprint program are counted apart from comparisons.

## 5. Order of work

1. Tests, rehearsal, a partial dry run of the new controls, and K01 calibration.
2. Candidate 3 frozen by digest.
3. S01–S09 and all disclosed controls, twice.
4. Evidence sealed. **Stop for independent acceptance.**

Any later change to a file in the manifest makes a new candidate. After the code package is released, it would also need a new sealed fault set.

**Independent Docker replay remains open.** The reviewer asked for it before any release, and this work does not replace it.

**Still outside scope:** subject and host execution, both package releases, VPS use, upstream contact, pull requests and RLT-RV changes.
