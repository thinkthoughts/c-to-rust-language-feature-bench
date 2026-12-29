# RLT-CM-001B — Amendment-004

**Date:** 2026-12-29 · **Follows:** `8ae0c4652cf22c4d0b20cb4c8cf2c73586b8fbf0`, the independent review that held Candidate 3
**Preserved unchanged:** registration, Amendments 001 to 003, all reviews, `harness/`, `harness-3/`, `candidate/`, `candidate-3/` and every failed record. Candidate 4 lives in `harness-4/` and `candidate-4/`.
**State:** no model-generated subject or host file has been compiled or executed. Both blinded packages remain sealed, and nothing in this work requested or read them.

Written before Candidate 4 was frozen. Subjects, inputs, seeds, control texts, compiler profiles, hypotheses, stage order, gates and limits are unchanged. Where this amendment and earlier text differ, this amendment governs.

## 1. Authority

Owner direction, 2026-12-29: "Register Amendment-004 addressing R06–R08. Build, test and seal Candidate 4, preserving all previous candidates and evidence. Repeat disclosed controls only, then stop for independent acceptance and Docker replay." The owner added: "All three release gates remain closed."

All three findings are accepted. The review's own script gave `DECIDED` for all four defects on Candidate 3 here too.

**Common cause:** Candidate 3 checked that records agreed with each other, but sometimes trusted a stored flag or digest without going back to the values or files behind it. The same mistake was found in five places the review did not name, listed in section 3.

## 2. Corrections

### R06 — What is on disk must be what was sealed

- Every time a segment is read, all its files are hashed again: records, approvals, harness copy and artifacts.
- The directory must hold exactly the sealed files. A changed, missing or added file, an empty directory or a link gives `REFUSED`.
- The sealed artifacts must be exactly the executables and reference objects that the results record. Every program that ran must have its digest recorded.
- This covers both runs and the witness step. It is repeated before each later stage, at the detection freeze, before the witness step and at the final decision.
- The detection freeze also names each file of an earlier failed attempt. A campaign may hold nothing that no stage wrote.

### R07 — One sandbox check, used everywhere

- Segments and the witness step use the same check: pinned image, exact flags, exactly nine probes, and a record made during that step.
- Each probe is judged again from what it observed, in the sandbox and in its control container. A stored `passed` cannot replace that.
- The witness step must also have a sealed approval, a closed clock, the candidate's own harness copy, and exactly the replayed programs.

### R08 — Difference is derived, never read from a flag

- Rust differs from C when it panicked, or when its value is not equal to the C value. The stored flag must agree with that.
- A record that contradicts itself is `unresolved`: equal values marked as different, a panic that also has a value, a missing or impossible value, or a wrong type.
- A consistent record with equal values is `invalid`, because the fault does not differ from C there. A stale, unfinished or abnormal replay stays `unresolved`.
- At the decision, each witness is checked again against the released package, the frozen build and digest from both runs, the input streams and the author's values.
- `report.py decide` therefore now needs the witness package and the input streams. It checks the owner's witness approval before opening the package.

## 3. The same mistake elsewhere

| Place | Now |
|---|---|
| Replay of a detected divergence | Needs differing values, as in R08 |
| List of divergences in a run record | Equal values or tallies that do not fit give `INCONCLUSIVE/INCOMPLETE_TOOL` |
| Compile and replay counts in the ledger | Counted again from the recorded steps |
| Public runner result marked `accepted` | Needs both programs compiled and equal exit codes |
| C reference builds | Must be identical in all three segments of a run that build them |

None of these changes a result in the sealed Candidate 3 control runs.

## 4. Negative controls

NC9, the decision-rule set that runs inside every `controls` segment, grows from 66 to 124 checks. Each new check breaks one thing in a complete synthetic campaign and expects a refusal, or tests one rule directly. Together they cover the review's four defects and every rule above. NC1 to NC8 are unchanged.

`tests/rehearsal.py` also repeats the main defects on real files, compiled from hand-written stand-ins, for both runs and the witness step.

## 5. Ledger

[accounting.json](accounting.json) governs. **No cell, comparison, replay, compilation or limit changes.** One run stays at 315,346,634,980 comparisons with replays, and both runs at 630,693,269,990.

Two entries outside the runs change:

- K01 calibration is done once more, for 103,482,403,240 comparisons over four calibrations.
- Candidate 3's two control runs are listed as superseded. They are preserved and never combined with Candidate 4.

## 6. Order of work

1. Tests, rehearsal and K01 calibration.
2. Candidate 4 frozen by digest.
3. S01–S09 and all disclosed controls, twice.
4. Evidence sealed. **Stop for independent acceptance and independent Docker replay.**

Any later change to a file in the manifest makes a new candidate.

**Still outside scope:** subject and host execution, both package releases, VPS use, upstream contact, pull requests and RLT-RV changes.
