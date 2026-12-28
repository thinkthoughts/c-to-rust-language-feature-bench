# RLT-CM-001B — Amendment-002

**Date:** 2026-12-28 · **Follows:** `ac01440e7217785268d88a11e17c732bdaf10ba9` (G1 and G2 closed)
**Preserved unchanged:** the registration, Amendment-001 and every review record.
**State:** harness development on disclosed controls only. No model-generated subject has been compiled or executed. No blinded package, key or witness has been requested or received.

Written before the harness candidate was frozen and before any model-generated subject ran. Subjects, inputs, seeds, control texts, compiler profiles and time limits are unchanged. Where this amendment and earlier text differ, this amendment governs.

## 1. Authority

Owner direction, 2026-12-28: "Register the remaining safeguards and corrected resource accounting. […] Implement and test the harness exclusively against disclosed controls. […] Stop before model-generated subject execution or blinded package release."

A second owner direction the same day requires explicit owner approval at three points. "Neither release gate opens automatically."

| Gate | Opens | Earliest point |
|---|---|---|
| `subject-execution` | Compiling or running any model-generated subject or host file | Candidate frozen and independently reviewed |
| `code-package-release` | Blinded fault code | Candidate frozen and accepted |
| `witness-package-release` | Blinded witnesses | Both detection runs and their results frozen |

The harness refuses each closed stage unless given a record that names the gate, the exact candidate digest and the owner's words. This lock prevents accidents. It cannot show that an approval is genuine; the owner's message does that. A second lock refuses any body whose text matches one of the 26 frozen subjects.

## 2. Safeguards carried over from the G1 review

**D1. Same-count control, K06b.** One input is skipped and its predecessor is repeated, so the count stays at 16,777,808. Expected: `INCONCLUSIVE/INCOMPLETE_COUNT`, with "fingerprint differs" as the reason. K06, the missing comparison, stays as registered.

**D2. Wording limits.**

- The consumption fingerprint is a **diagnostic**. It detects the tested kinds of omission, repetition and reordering. It does not prove correct consumption against arbitrary faults or dishonesty.
- Amendment-001 B4 called detection "certain" when a witness lies in the stream. That holds only with a valid witness, a complete run, a successful replay and a working harness.
- **H-A covers the registered tested inputs.** If all 26 bodies agree, the result is `CONTRADICTED_ON_TESTED_INPUTS`. For the three sampled functions it says nothing about untested inputs.

## 3. Corrected accounting

[accounting.json](accounting.json) governs, and is produced by [tools/accounting.py](tools/accounting.py) from Amendment-001's ledger.

| Comparisons, upper limit | One run | Both runs |
|---|---:|---:|
| Amendment-001 | 315,245,968,005 | 630,491,936,010 |
| K06b | + 16,777,808 | + 33,555,616 |
| Witness replays: once, after both runs | − 30 | − 30 |
| **Corrected** | **315,262,745,783** | **630,525,491,596** |

Further corrections:

- **Harness builds were missing.** Each candidate build also needs one bridge and one link; each C pair needs one link; each run needs three shared objects. That is 325 per run, listed apart from the 313 Rust and 203 C compilations.
- **Six disclosed faults moved behind a gate.** The public-harness test inserts them into model-generated host translations. Compiling those files needs `subject-execution`, so this stage is excluded from the disclosed controls. The mechanism is tested on hand-written hosts.
- **Work outside the two runs is logged separately:** one K01 calibration (25,870,600,810 comparisons), development tests, inputs hashed by the independent fingerprint program, and repeated setup for each separately approved segment.

## 4. Environment details fixed before the freeze

| Item | Decision |
|---|---|
| D3. Scratch space | **2 GiB instead of 4 GiB.** Scratch memory counts toward the 4 GiB memory limit, so a 4 GiB scratch limit could never be observed. This is stricter than registered |
| D4. Writable areas | `/scratch` only. Shared memory is removed and the message-queue directory is read-only |
| D5. Rust profiles | The registered flags plus `--crate-type rlib --crate-name subject`, which let the harness call the body. Overflow behavior is checked by K11 |
| D6. Public runner timeouts | 5 s for K09, matching 001A; 30 s for faults, matching upstream |
| D7. Reference build | C1 to C6 are built once per segment and reused by digest |

**Found by the probes during setup.** The first sandbox failed S02, because `/dev/mqueue` was writable, and S04, because the compiler had no usable temporary directory. A second attempt stopped at S04 because scratch disallowed execution. The configuration was corrected before any harness code ran in it. The first failed record is kept in the evidence.

## 5. Order of work

1. Environment pinned; S01–S09 pass.
2. Harness tested on hand-written code; K01 calibration.
3. Candidate frozen by digest.
4. All open disclosed controls run twice on the frozen candidate (K10).
5. Evidence sealed. **Stop for independent review.**

Any later change to a file in the candidate manifest creates a new candidate and repeats steps 2 to 5. If a blinded package had already been released, a new sealed set would also be needed.

A registered run now completes in separately approved segments. The registered limits of 12 hours per run and 24 hours for both apply to the sum of the segments. S01–S09 are repeated at the start of each segment. Final decisions still need the subject controls and all disclosed controls to match in both runs.

## 6. Integrity

`python3 amendments/002/tools/verify_002.py` checks that everything present at `ac01440` is unchanged and recreates the ledger. Amendment-001's own verifier now reports one failure, "all later changes are inside amendments/", because review records and this work were added elsewhere. Its digest checks still pass, and it is left unedited.

**Still outside scope:** model-generated subject execution, package release, VPS use, upstream contact, pull requests and RLT-RV changes.
