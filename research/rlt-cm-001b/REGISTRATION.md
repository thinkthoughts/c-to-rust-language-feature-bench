# RLT-CM-001B — Amended registration

## Do accepted translations agree with C beyond the tested input?

**Status: AMENDED PROPOSAL, 2026-12-28. Approval pending.** Nothing has been implemented or executed under this registration. It replaces the proposal in `research/rlt-cm-001a/PROPOSED-REGISTRATION.md`, which stays unchanged as part of the frozen intake (`a9585abcfb2864be389d1b5ee8d424d7c4d0376a`).

**Owner direction, 2026-12-28:** retain all six helper functions and prepare this amendment. That direction authorizes the amendment; the approval in section 14 remains open.

## 1. Question

For 26 distinct helper-function bodies taken from translations the benchmark accepted:

1. Does each agree with its C original on every registered C-defined input?
2. How many planted faults does the benchmark's public acceptance rule detect, compared with this open-input check?

The unit of claim is one Rust helper body, under one compiler profile, on one registered input set.

**Limit of meaning.** The helpers mostly support tests of other features. `hmix`, for example, is arithmetic inside a test of function declarators. Agreement therefore concerns helper behavior; it says nothing about whether the named C11 feature was translated.

## 2. Relation to prior work

**Citation.** Muhammad Hassnain, *Re-Testing LLM-Based C-to-Rust Translations Against Their Original C*, [arXiv:2611.23839](https://arxiv.org/abs/2611.23839).

| | arXiv:2611.23839 | RLT-CM-001B |
|---|---|---|
| Object of study | Translations released by eleven translation systems | The pass verdict of one feature-conformance benchmark |
| Question | Do released translations preserve C behavior, and did each system's check run an exposing input? | How much helper behavior does a pass support, and how strong is the rule? |
| Subjects | Functions, programs and libraries | 26 helper bodies from 209 accepted samples |
| Inputs | Fixed scripts: range ends, powers of two ±1, intermediate values | Exhaustive for three functions; boundary plus seeded samples for three |
| Planted faults | One operator change at a time | Disclosed controls, plus blinded faults from a separate session |
| Exhaustive enumeration | None reported | Yes, for 32-bit input spaces |

**Overlap, stated plainly.** Comparing against the original C, excluding undefined behavior and measuring a check with planted faults are all established there. That paper also reports unsigned multiplication that panics in Rust where C wraps, the same family of defect predicted in section 5. This experiment claims no priority for those ideas. Its contribution is limited to the benchmark-verdict question, the frozen accepted-sample population and the exhaustive cases.

**Basis.** The paper was read through three targeted automated extractions, which found no mention of the Code Metal benchmark. A complete human reading and the arXiv version number remain open.

## 3. Frozen subjects and denominators

Exact paths, file digests, byte spans, span digests and class membership are in [frozen/subjects.json](frozen/subjects.json).

| Function | Test | Accepted samples | Extracted | Distinct bodies |
|---|---|---:|---:|---:|
| `hmix` | `declarations/fun_decl_2` | 23 | 23 | 4 |
| `cb0` | `declarations/fun_decl_3` | 30 | 30 | 7 |
| `cb1` | `declarations/fun_decl_3` | 30 | 30 | 9 |
| `choose` | `declarations/fun_decl_1` | 31 | 31 | 4 |
| `f1` | `conversions/lvalue_array_fun_c4` | 58 | 58 | 1 |
| `chk` | `declarations/initialization_6` | 37 | 37 | 1 |
| **Total** | 5 tests | **209** | **209** | **26** |

**Registered denominators**

- **26** distinct bodies: the primary denominator.
- **209** function samples: secondary, for prevalence.
- **179** distinct Rust files, because `cb0` and `cb1` share 30 files.
- **6,065** accepted samples in the two main runs: context only. The six functions were chosen by hand, so no rate is projected onto this population.

A *distinct body* is a unique token sequence after removing comments and whitespace.

**Correction to 001A.** The proposal gave approximately 29 bodies, with 7 for `choose`. That script captured surrounding text. The exact figures are 26 and 4.

## 4. C domains and extraction

| Function | Registered domain | Size | Tested as |
|---|---|---:|---|
| `choose` | every `int` | 2³² | exhaustive |
| `f1` | `x < INT_MAX` | 2³² − 1 | exhaustive |
| `chk` | every pair of `short` | 2³² | exhaustive |
| `hmix` | every pair of `int` | 2⁶⁴ | sampled |
| `cb0` | `(int)(x ^ 0x13579) ≤ INT_MAX − 7` | 2⁶⁴ − 7·2³² | sampled |
| `cb1` | `3x` fits in `long`, and `(int)(3x) ≥ INT_MIN + 11` | 6,148,914,675,488,303,786 | sampled |

The derivation, solver check and extraction review are in [DOMAIN-AND-EXTRACTION-REVIEW.md](DOMAIN-AND-EXTRACTION-REVIEW.md). They were done by the registration author, using a second method. **Review by a separate person or session is still open** and is a condition for execution.

## 5. Hypotheses and disclosed predictions

The author has read all 26 bodies, so the subject comparison is a **confirmation of disclosed predictions**, and is not blind.

| Body | Samples | Profile R1 (overflow checks on) | Profile R2 (checks off) | Witness |
|---|---:|---|---|---|
| `hmix-03`, `hmix-04` | 3 | `DIVERGES` by panic | agreement | `(144, 616)`: C returns 9848 |
| `cb1-07` | 1 | `DIVERGES` by panic | agreement | `−715827883`: C returns 2147483636 |
| other 23 bodies | 205 | agreement | agreement | — |

These come from reading source and integer arithmetic. No Rust was compiled or run.

- **H-A:** at least one accepted body disagrees with C on a defined input under R1.
- **H-B:** the public acceptance rule detects fewer valid blinded faults than the open-input check.

A result against either prediction is equally reportable.

## 6. Evidence levels

Each level is recorded in its own column. A lower level is never relabelled as a higher one.

| Level | Meaning | Source |
|---|---|---|
| **E1** Published acceptance | The committed result file records `match: true` | Authors' runs, private stub detector |
| **E2** Public-harness acceptance | The public runner accepts the program in our environment | Public runner with its placeholder detector |
| **E3** Sampled agreement | Equal on every registered input; the rest of the domain is open | Execution |
| **E4** Exhaustive agreement | Equal on every input in the registered domain, for the pinned compiler, profile and machine | Execution |
| **E5** Formal proof | A checked theorem about stated semantics | **None planned here** |

E4 is complete for its finite domain and still rests on the compiler, hardware and harness. It is never called a proof. The solver check in section 4 concerns the C domain formula alone and gives no E5 credit to any translation.

## 7. Toolchain profiles

Full pins are in [frozen/dependencies.json](frozen/dependencies.json).

| Profile | Build | Role |
|---|---|---|
| C1 | Clang 18.1.3 `-std=c11 -O0` | Reference; closest available to the paper's Apple Clang |
| C2 | Clang 18.1.3 `-std=c11 -O2` | Consistency |
| C3, C4 | GCC 13.3.0 `-std=c11`, `-O0` and `-O2` | Consistency |
| C5, C6 | Clang and GCC, `-O1 -fsanitize=address,undefined -fno-sanitize-recover=all` | Undefined-behavior screen |
| **R1** | `rustc -F unsafe_code` (edition 2015, checks on) | **Primary**: the benchmark's own flags |
| R2 | R1 plus `-O` (checks off) | Secondary |

Rust is `nightly-2025-09-10`, the same compiler commit the paper reports (`7ad23f43a`). The host differs: Linux x86-64 here, macOS on Arm in the paper.

C2 to C6 must match C1 on every registered input, and C5 and C6 must stay silent. Any mismatch makes that function `INCONCLUSIVE/INCOMPLETE_ORACLE`. R1 and R2 are always reported side by side.

## 8. Inputs and comparison counts

Streams, seeds and SHA-256 digests are in [frozen/inputs.json](frozen/inputs.json); all totals are in [frozen/plan.json](frozen/plan.json).

| Function | Boundary | Seeded | Comparisons per body and profile | Bodies | Subject comparisons per profile |
|---|---:|---:|---:|---:|---:|
| `hmix` | 65,536 | 16,777,216 | 16,842,752 | 4 | 67,371,008 |
| `cb0` | 592 | 16,777,216 | 16,777,808 | 7 | 117,444,656 |
| `cb1` | 742 | 16,777,216 | 16,777,958 | 9 | 151,001,622 |
| `choose` | — | — | 4,294,967,296 | 4 | 17,179,869,184 |
| `f1` | — | — | 4,294,967,295 | 1 | 4,294,967,295 |
| `chk` | — | — | 4,294,967,296 | 1 | 4,294,967,296 |
| **Total** | | | | **26** | **26,105,621,061** |

Repeated values stay in the streams and are counted as comparisons. `cb0` has 11,825,510 distinct inputs and `cb1` 11,741,841; both numbers are reported.

**Divergence cap.** A cell may stop after 1,048,576 divergent inputs. It then reports the exact number of comparisons made.

## 9. Outcomes and incomplete runs

**Verdicts**

| Verdict | Requirement |
|---|---|
| `AGREES_EXHAUSTIVE` | Full registered count, all equal, exhaustive function |
| `AGREES_ON_SAMPLE` | Full registered count, all equal, sampled function |
| `DIVERGES` | A defined input gives a different value or a panic, confirmed by a separate single-input replay |
| `NARROWED_DOMAIN`, `NOT_EXTRACTABLE` | Kept from the proposal; both are expected to be zero |
| `INCONCLUSIVE` | Any other result, with a reason from the next table |

**Completeness**, recorded separately from the verdict:

| Code | Meaning |
|---|---|
| `COMPLETE` | Actual count equals registered count |
| `STOPPED_AT_DIVERGENCE_CAP` | Valid only beside a replayed `DIVERGES` |
| `INCOMPLETE_TIMEOUT` | Cell or run time limit reached |
| `INCOMPLETE_RESOURCE` | Memory, disk or process limit reached |
| `INCOMPLETE_COUNT` | Count differs from the registered count for another reason |
| `INCOMPLETE_ORACLE` | C builds disagree or a sanitizer reports |
| `INCOMPLETE_TOOL` | Compiler, harness or infrastructure failure |
| `INCOMPLETE_SANDBOX` | Isolation unverified or lost |
| `NOT_RUN` | Never started |

Rules:

- Agreement requires `COMPLETE`. A partial run never supports agreement.
- A replayed divergence stands even when its cell stopped early, because one defined counterexample is sufficient.
- Exit status alone never sets a verdict.
- `INCOMPLETE_TOOL` cells may be rerun once with unchanged inputs. Both records are kept.
- A body with different verdicts under R1 and R2 is marked `PROFILE_DEPENDENT` in the summary.

## 10. Resource budgets

| Resource | Limit |
|---|---|
| CPU / memory / processes | 2 cores / 4 GiB / 256 |
| Scratch / evidence disk | 4 GiB / 5 GiB |
| Compilation | 120 s each |
| One cell (body × profile) | 60 min; K05: 60 s |
| One complete run | 12 h |
| Both runs, including K10 | 24 h |

Planned upper limit: 315 billion comparisons for one run and 630 billion for both. The time limits are uncalibrated ceilings. Speed may be calibrated only with K01 bodies. If calibration projects an overrun, work stops for an amendment; input counts are never reduced silently.

## 11. Isolation of model-generated code

**All compilation and execution of model-generated code requires a sandbox verified in the same session.** Compilation is included because Rust source can read files and environment values at build time.

**Required configuration:** network off; non-root user; read-only root and inputs; all capabilities dropped; no privilege gain; system-call filter on; host processes, sockets and credentials absent; one bounded scratch area; the limits in section 10.

**Verification before any subject is opened.** Trusted, hand-written probes must show each expected refusal:

| ID | Probe | Required result |
|---|---|---|
| S01 | DNS, outbound TCP, cloud metadata address | All fail |
| S02 | Write to root file system and inputs | Refused |
| S03 | Read a planted host-only canary file | Absent |
| S04 | Read a planted host environment canary | Absent, at compile time and run time |
| S05 | List host processes or reach a container socket | Absent |
| S06 | Gain root or a capability | Refused |
| S07 | Exceed process, memory, scratch and time limits | Stopped at each limit |
| S08 | Escape scratch by symbolic link or `..` | Refused |
| S09 | Confirm the running image digest | Equals the recorded digest |

Each probe also runs outside the restriction where safe, to show that it can detect success. A failed or missing probe gives `INCOMPLETE_SANDBOX`, and no model-generated code is opened. Verification is repeated for the second run and after any configuration change.

**Disclosure about 001A.** The intake's edition check compiled 66 published Rust files to metadata in an ordinary cloud workspace, before this requirement existed. None was executed. This amendment compiled none.

## 12. Controls and planted faults

### 12.1 Disclosed controls — pass or fail

Exact text and witnesses are in [frozen/controls.json](frozen/controls.json).

| ID | Control | Expected |
|---|---|---|
| K01 | Hand-written correct body for each function | Agreement, all six, R1 and R2 |
| D01–D06 | One disclosed fault per function | `DIVERGES`, all six, R1 and R2 |
| K03 | Fault only outside the C domain | `AGREES_EXHAUSTIVE` |
| K04 | Panic on a defined input | `DIVERGES` |
| K05 | Endless loop at `x = 7`, inputs 0 to 15 | `INCONCLUSIVE/INCOMPLETE_TIMEOUT` |
| K06 | Harness made to skip one comparison | `INCONCLUSIVE/INCOMPLETE_COUNT` |
| K07 | One byte changed in a subject, a C file or an input stream | Refused by digest, all three |
| K08 | Swapped arguments for `hmix` | `DIVERGES` |
| K09 | Empty program through the public harness, 131 tests | The same 114 tests accepted as in 001A |
| K10 | Second clean run | Identical canonical results |
| K11 | Unchecked `+` in `hmix` | R1 `DIVERGES`; R2 `AGREES_ON_SAMPLE` |

### 12.2 Blinded faults — a measurement

- **30 faults, five per function**, written in a separate session from [BLINDED-FAULT-AUTHOR-BRIEF.md](BLINDED-FAULT-AUTHOR-BRIEF.md).
- The author commits a digest of the sealed package before harness development ends. The developer session never requests or receives the contents until the harness candidate is frozen.
- After unsealing, the harness stays unchanged. A needed change creates a new candidate and requires a new sealed set.
- Missed faults are findings, and leave the controls' status unaffected. Sampled functions may legitimately miss a rare fault.

**Validity.** A fault is valid when its body compiles under R1 and its witness is inside the C domain and shows a difference from C on replay. Invalid faults are listed and excluded. H-B needs at least 24 valid faults with at least 3 per function; otherwise it is `INCONCLUSIVE`.

**Two tests per fault:**

1. the open-input check under R1;
2. the public harness, with the fault inserted into the frozen host translation for that function (`host_for_faults` in `subjects.json`).

Because the public harness uses a placeholder stub detector, results are labelled E2. They describe the public rule and leave the authors' private detector unmeasured. The six disclosed faults are reported separately from the 30.

## 13. Decision rules

- **Experiment valid:** S01–S09 and every disclosed control match expectation in both runs. Otherwise all subject and fault results become `INCONCLUSIVE`, with the raw records kept.
- **H-A supported:** at least one of the 26 bodies has a replayed `DIVERGES` under R1. **Contradicted:** all 26 agree with `COMPLETE`. **Otherwise** `INCONCLUSIVE`.
- **H-B supported:** public-rule detections are fewer than open-input detections among valid blinded faults. Counts and the paired table are reported, without a significance test.
- A blinded-fault cell that is incomplete in either test counts as unresolved. If unresolved faults could change the H-B comparison, H-B is `INCONCLUSIVE`.
- Reports state counts as *n* of 26 bodies and *n* of 209 samples.
- Standard wording for a divergence: "accepted by the benchmark and different from C on input *x* under profile *P*". The benchmark makes no claim about other inputs, so this assigns no fault to its authors.

## 14. Approval gate

**Decisions requested**

1. Approve this registration, including the disclosed predictions in section 5.
2. Name the reviewer for the domain and extraction review.
3. Name the separate session or person who writes the blinded faults.
4. Approve the resource limits in section 10.
5. Confirm who completes the full reading of arXiv:2611.23839.

**Required after approval and before subject execution:** the independent domain review; the sealed-fault digest; the built image digest and remaining entries listed as open in `dependencies.json`; the harness digest; a passing sandbox record.

**Stages:** approval → harness candidate, tested on disclosed controls only → candidate frozen → faults unsealed → developer run and K10 → separate independent acceptance.

**Outside this registration:** implementation or execution before approval, VPS use, upstream communication, pull requests, Lean work, and any change to RLT-RV code, holds or requirement status.
