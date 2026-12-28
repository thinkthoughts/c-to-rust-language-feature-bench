# RLT-CM-001B — Candidate 2 independent review

Date: 2026-12-28. Reviewer: ChatGPT, separate from Claude registration/harness author and blinded fault-author session. Previously reviewed G1 and recommended safeguards; not blind to the registration or disclosed predictions. The prior custody deviation is disclosed in G2; no key or plaintext fault/witness was read. No model-generated subject or blinded package was accessed for execution.

Reviewed pin: `72801edb535f77b621d24a2d8b9fe22a08ec3a02`. Candidate manifest SHA-256 `0d2c88505bf5984ac742979f19fdd10ce2bed626b1decf294b3bacb3eb06e062`.

**Disposition: HOLD / candidate 2 not accepted for subject execution or either package release.** This is a static and evidence-integrity review, not independent Docker replay. Docker/Podman are unavailable in the reviewer environment. No experiment execution occurred; three host-only synthetic adjudication probes on extracted trusted Python functions were evaluated.

## Evidence verified

- Compare against `ac01440e7217785268d88a11e17c732bdaf10ba9`: three commits, additions only, 61 files under Amendment-002, candidate, and harness; prior files untouched.
- All 39 candidate file entries and 29 candidate seal entries checked by SHA-256 against pinned GitHub raw bytes: 68/68 matched. Both supplied Markdown files match their committed digests.
- Both controls-run JSONs report 66 cells, 108,015,439,174 comparisons per run; 45 complete agreements, 17 divergences (13 capped, four complete), two expected timeouts and two expected incomplete counts. Open-stage control checks and ledger report pass. Both sandbox JSONs record S01–S09 PASS and the pinned image; the canonical results share the same sealed hash. 36/36 selftest checks are recorded.
- Candidate 1 retained: five f1 C oracle cells INCOMPLETE_TOOL, oracle/all false, 86,540,602,699 comparisons. Symbol localization is a reasonable correction in principle; no independent linking/ABI replay performed.
- Scratch reduction to 2 GiB is substantively stricter and acceptable prospectively as disclosed, subject to actual resource completeness. K01 projection 0.887 h/run is encouraging, not an end-to-end measured duration. The two omitted ledger items must be appended before further execution (36 symbol-localization operations per segment; two actual calibrations). Public-path controls using real hosts remain NOT_RUN, not passed.

## Blocking findings

### R01 — Final decision does not enforce two complete registered runs

`harness/src/report.py:decide` accepts one controls results directory, one subjects directory, one blinded directory, one blinded-public directory and witness results. It neither consumes both registered runs nor requires K10 across complete detection segments, nor includes disclosed-public controls or candidate/segment seal, roster, and aggregate ledger validation. `core.decide_HA` checks only length 26, not identity/uniqueness or matching registered profile. `decide_HB` likewise assumes well-formed unique rows. Synthetic probe: one run, 26 duplicated subject identifiers, no disclosed-public evidence or K10, fabricated-but-well-shaped control all=true and 30 unique synthetic fault rows produced H-A SUPPORTED, H-B SUPPORTED and 26 bodies diverging. This is an adjudication counterexample, not subject execution.

Require exact subject class/profile roster and fault ID/function/profile roster, both runs, matching canonical results for all required segments, all applicable controls and per-stage artifact/seal checks. Refuse missing/duplicate/mismatched records and evaluate only valid committed outputs. Require cumulative per-run and both-run resource accounting, not the current fresh LIMITS['run'] timer created for every segment. No final positive verdict without complete required evidence.

### R02 — Integrity and replay failures may still yield divergence

`core.py:judge` computes INCOMPLETE_COUNT for a fingerprint mismatch but subsequently returns DIVERGES if replay appears to agree. Synthetic valid cb0 witness, wrong chain fingerprint, apparently successful replay returns DIVERGES/INCOMPLETE_COUNT. Amendment-001 A2 requires INCONCLUSIVE on mismatched fingerprint, including capped-prefix checks. The candidate selftest explicitly expects the weaker result for an invalid prefix. Preserve raw independently verified counterexample as a separate diagnostic if desired, but do not treat integrity-failed cells as accepted registered detection. A legitimate counterexample before a timeout is distinct from an invalid consumption fingerprint.

The same judge accepts replay with finished/differs flags but exit=-9 and timed_out=true; synthetic probe yields DIVERGES/COMPLETE. Require fresh replay progress, successful exit, no timeout/resource failure, exact record, domain and independent C correspondence. `incell.py:one` reuses /scratch/one across replays without removing it first; a later executable that exits before opening the record can leave stale output. Test no-result, stale record, timed-out and nonzero-exit cases with trusted fixtures, plus mismatch on divergent cells.

### R03 — Witness release validates an incomplete freeze and unbound executable

`harness.py:main` witness gate checks two canonical.json digests of the supplied detection directories, but does not require the two public-fault detection results or all necessary segment seals/rosters. It copies R1 executable artifacts from the first directory without comparing their bytes to the canonical recorded artifact digests. `witness` submits `expect={}` for replay jobs. It also does not check strict package witness schema/unique IDs/full roster; it collapses failed infrastructure replay into invalidity. Require explicit owner approval binding both runs' open-input and public detection manifests and canonical results to the frozen candidate; verify stored artifact bytes against frozen hashes, ensure fresh successful replay, validate witness package structure and ID joins, report mismatch with author-recorded predictions and separate invalid faults from unresolved infrastructure. Do not change detection counts based on witness-driven reruns.

### R04 — Stage authorization/provenance gaps

`core.STAGE_NEEDS` maps blinded-public to code-package-release alone, although it compiles model-generated full host files and project instructions independently require subject-execution approval. Require both scopes for that stage. Runtime approval compares the hash of CANDIDATE.json but does not enforce its listed file digests at each stage; freeze.py check is an external manual step. Require manifest verification before opening approved stages; test modified harness or input/approval files. Public jobs use the same sandbox definition but do not verify returned image identity (unlike Run.job); require verified image and budget for every public segment, reject missing/partial runner result appropriately. No gate is genuine merely because a JSON file claims owner approval.

### R05 — Public rule detection attribution

The public path checks mutant host acceptance, but no pinned-environment unmodified-host baseline is required before interpreting rejection as mutation detection. A host that already fails on Linux can generate a misleading apparent detection. Before unblinding, prospectively register and account for six unmodified-host baseline checks (or deduplicate identical hosts by digest), under the subject-execution gate. If a host does not compile/pass the baseline, keep that comparison unresolved rather than attributing rejection to the inserted mutation. Clarify public runner failure/timeout classification; report baseline and disclosed-public outcomes separately from the private original stub detector.

## Required next candidate

Register corrections prospectively in Amendment-003; preserve candidate 2, sealed controls, all previous failures and review records. Add independent negative controls targeting R01–R05 with hand-written/synthetic fixtures only. Reconcile compilation, symbol localization, all calibration and segment counts, and the cumulative time ledger. Freeze candidate 3 and repeat disclosed controls and sandbox probes twice before requesting independent acceptance. No model-generated subject/host compilation or execution, no package or witness release, no VPS, upstream communication or RLT-RV changes. The earlier G1/G2 gates remain closed; the two encrypted packages remain sealed.

Independent Docker replay is still open and must be performed in an authorized isolated environment before release; the present review establishes concrete code-level defects despite the valid existing developer seals and positive disclosed-control records.
