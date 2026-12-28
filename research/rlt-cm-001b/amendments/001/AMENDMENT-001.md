# RLT-CM-001B — Amendment-001

**Date:** 2026-12-28 · **Amends:** registration commit `fde5e73a21d96914042cc5719449e83ecd3e47f5`, preserved unchanged
**State:** conditionally approved; stopped at two open gates (section 6). No harness exists. No model-generated subject was compiled or executed.

## 1. Approval record

Owner direction, 2026-12-28: "Conditional approval of RLT-CM-001B is granted, subject to the registered pre-execution gates."

This settles the registration, its disclosed predictions and its resource limits, subject to the gates. The direction also named three safeguards: **input coverage, blinded witness isolation and exact resource accounting**. Their detailed wording below was drafted by the registration author from those names and awaits the owner's confirmation.

Where this amendment and the registration differ, this amendment governs. Subjects, inputs, seeds, controls, profiles, hypotheses and time limits are unchanged.

## 2. Safeguard A — input coverage

**Purpose:** show how much was tested, and prove that the harness used every registered input.

**A1. Coverage beside every agreement.** Each agreement result states the figures below. `AGREES_ON_SAMPLE` is never reported without them.

| Function | Domain size | Comparisons | Distinct inputs | Share of domain |
|---|---:|---:|---:|---:|
| `choose` | 4,294,967,296 | 4,294,967,296 | 4,294,967,296 | all |
| `f1` | 4,294,967,295 | 4,294,967,295 | 4,294,967,295 | all |
| `chk` | 4,294,967,296 | 4,294,967,296 | 4,294,967,296 | all |
| `hmix` | 1.84 × 10¹⁹ | 16,842,752 | 16,842,752 | 9.1 × 10⁻¹³ |
| `cb0` | 1.84 × 10¹⁹ | 16,777,808 | 11,825,510 | 6.4 × 10⁻¹³ |
| `cb1` | 6.15 × 10¹⁸ | 16,777,958 | 11,741,841 | 1.9 × 10⁻¹² |

About 30% of the `cb0` and `cb1` streams repeat earlier small values. Distinct inputs are therefore the coverage figure, and comparisons are the workload figure. Coverage by sign and magnitude is in [coverage.json](coverage.json).

**A2. Consumption fingerprint.** For each completed cell, the harness computes a count, sum, XOR and order-sensitive chain from the values it passes to the Rust function. All four must equal the values frozen in `coverage.json`. A mismatch gives `INCONCLUSIVE/INCOMPLETE_COUNT`, even when the count alone is right. K06 must fail this check too.

For a cell stopped at the divergence cap, the fingerprint is compared afterwards with the same prefix of the frozen stream.

**A3. Frozen inputs only.** No input may be added, removed or reordered after this amendment. Any new input needs another amendment and is reported as a separate, later set.

**A4. Known limits.**

- Input coverage describes argument values. It is separate from line, branch or feature coverage.
- The registration author had read the subject bodies when the boundary sets were built. Detection rates for the disclosed predictions therefore carry no weight as evidence of the inputs' general power. The blinded faults measure that.
- The fingerprint detects accidental omission and reordering. It offers no protection against a deliberately dishonest harness.

## 3. Safeguard B — blinded witness isolation

**Purpose:** keep the fault author's witness inputs from influencing detection.

**B1. Two sealed packages.** Fault code and witnesses are encrypted separately, with separate keys and digests. The revised [author brief](BLINDED-FAULT-AUTHOR-BRIEF-R1.md) replaces the registered brief for the author's use.

**B2. Release order.**

1. The owner commits all four digests.
2. The harness candidate is tested on disclosed controls and frozen.
3. The **code** package is released. Faults are compiled in the verified sandbox.
4. Both registered tests run, including the second clean run. Raw results are frozen and their digest committed.
5. Only then is the **witness** package released for the validity replay.

**B3. Witnesses never count as detection.** The open-input check detects a fault only through the frozen streams. A valid fault that the streams miss stays a miss. Witnesses are never added to a stream, a control or a rerun.

**B4. Overlap is reported.** After release, each witness is marked as inside or outside the frozen stream. Results are shown for both groups, since a witness inside the stream makes detection certain.

**B5. Leaks.** Early exposure of code or witnesses to the registration or harness session is recorded. Exposed faults leave the blinded denominator and become disclosed cases. If fewer than 24 valid blinded faults remain, or fewer than 3 for any function, H-B is `INCONCLUSIVE`.

**B6. Author exposure.** The frozen input streams and generator are public in this repository. The author must leave them unread and declare any exposure.

## 4. Safeguard C — exact resource accounting

**C1. Corrected ledger.** The registered total omitted control K06 and the single-input replays. [accounting.json](accounting.json) now lists every stage and governs wherever it differs from `frozen/plan.json`.

| | One run | Both runs |
|---|---:|---:|
| Registered figure | 315,229,190,039 | 630,458,380,078 |
| K06 | + 16,777,807 | |
| Witness validity replays | + 30 | |
| Divergence replays, at most | + 129 | |
| **Corrected upper limit** | **315,245,968,005** | **630,491,936,010** |

One run also plans 313 Rust compilations, 203 C compilations, 167 public-harness programs and 403,188,144 bytes of sampled input. The both-runs column doubles every stage; the witness replay may be performed only once, which would leave that column 30 high.

**C2. Exact and upper-limit figures stay distinct.** Stages that may stop at the divergence cap are upper limits. All other stage counts are exact and must be met.

**C3. Actual figures.** Every cell records planned and actual comparisons, replays, completeness code, wall time, CPU time, peak memory, bytes written, start and end times, and artifact digests. Compilations record wall time, peak memory and exit status. Sandbox probes and the image build have their own ledger.

**C4. Closing check.** For each stage, planned count minus actual count must be fully explained by named cells and completeness codes. An unexplained difference of one comparison makes the run `INCONCLUSIVE`. Failed and repeated attempts stay in the ledger with their cost.

**C5. Limits unchanged.** Fitting the corrected total into 12 hours needs an average of at least 7,297,361 comparisons per second. This is arithmetic and makes no performance claim.

## 5. Literature record: arXiv:2611.23839v1

| Field | Entry |
|---|---|
| Work | M. Hassnain, *Re-Testing LLM-Based C-to-Rust Translations Against Their Original C* |
| Version | v1, as stated by the owner. The text retrieved here showed no version stamp |
| Review status | **Reviewed through full-text AI-assisted reading** |
| Human review | **None.** This entry must never be cited as human review |
| Method in this session | Automated reader over the full PDF text, five question sets, including one pass through every section. Tables and figures were seen as extracted text only |
| Effect on the registration | Section 2's comparison stands, including its stated overlap |

The reading supports two safeguards. It found that the paper lets planted-bug detection use the author's own inputs without a separate witness set, and that total compute is unreported. These are observations from an automated reading, offered as context and without criticism of the author.

This closes decision 5 of the registration on the owner's terms.

## 6. Gates

| Gate | State | Record |
|---|---|---|
| G1 Independent domain and extraction review | **OPEN** — reviewer unnamed | [records/DOMAIN-REVIEW-RECORD.md](records/DOMAIN-REVIEW-RECORD.md) |
| G2 Receipt of the sealed fault packages | **OPEN** — author unnamed | [records/SEALED-PACKAGE-RECEIPT.md](records/SEALED-PACKAGE-RECEIPT.md) |
| G3 Harness candidate frozen | Waits for G1 and G2 | |
| G4 Image digest and remaining dependency entries | Waits for G1 and G2 | |
| G5 Sandbox verified, S01–S09 | Waits for G4 | |

**Stricter order.** The registration allowed harness development before G1 and G2. The owner's direction stops work until both are complete, so harness development also waits.

**Still outside scope:** compiling or executing model-generated subjects, harness implementation, VPS use, upstream contact, pull requests and RLT-RV changes.

## 7. Integrity

`python3 amendments/001/tools/verify_amendment.py` confirms that every registered file equals commit `fde5e73`, and recreates `coverage.json` and `accounting.json`. The coverage step compiles one small hand-written C program that contains no subject code.
