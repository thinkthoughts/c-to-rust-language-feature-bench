# RLT-CM-001B harness, candidate 4

Compares a Rust helper body with its C original on the registered inputs, inside a verified sandbox. Amendment-004 explains what changed since candidate 3. Candidates 2 and 3 are kept in `../harness/` and `../harness-3/`.

| Path | Role |
|---|---|
| `environment.json`, `image/` | Pins, Dockerfile, locked package list, rebuild script; same image as candidates 2 and 3 |
| `src/sandbox.py`, `probes/` | The only sandbox definition, and S01–S09 |
| `src/driver.c`, `src/prefix.c`, `src/bridge.rs` | Comparison loop, independent fingerprint, panic bridge |
| `src/incell.py` | Runs inside the sandbox: compile, run, replay. Decides nothing |
| `src/core.py` | All rules: gates, verdicts, rosters, seals, ledger, witness classes and decisions |
| `src/harness.py` | Segments, detection freeze and witness step |
| `src/public.py` | Unmodified public benchmark runner with fixed programs |
| `src/report.py`, `src/freeze.py` | K10, checks, time, projection, decision; candidate manifest |
| `tests/negatives.py` | NC9: decision-rule checks on synthetic records, without containers |
| `tests/selftest.py`, `tests/rehearsal.py` | Live tests and full rehearsal, on hand-written code only |

## Review and replay

```sh
harness-4/image/build.sh CONTEXT_DIR                      # must print the digest in environment.json
mkdir STREAMS && python3 -I tools/freeze_inputs.py STREAMS | cmp - frozen/inputs.json
python3 -I harness-4/src/freeze.py check
python3 -I harness-4/tests/negatives.py                   # needs no container
python3 -I harness-4/tests/selftest.py DIR STREAMS
python3 -I harness-4/tests/rehearsal.py DIR STREAMS
python3 -I harness-4/src/harness.py segment controls --campaign C --run 1 --streams STREAMS     # then --run 2
python3 -I harness-4/src/report.py k10 C controls
```

Needs Docker, Python 3.12 and `numpy==2.5.3` for the streams. The image digest is only comparable in a containerd image store.

## Closed stages

Order inside each run: `controls`, `subjects`, `disclosed-public`, `blinded`, `blinded-public`. After both runs: `freeze-detection`, `witness`, then `report.py decide CAMPAIGN CODE_PACKAGE WITNESS_PACKAGE STREAMS`.

Each `--approval FILE` holds one approval that the owner has already given:

```json
{"gate": "subject-execution", "candidate_sha256": "digest of candidate-4/CANDIDATE.json", "approved_by": "owner",
 "owner_words": "exact quotation", "source_message": "where the owner wrote it"}
```

The witness approval also needs `"detection_freeze_sha256"`. `blinded-public` needs two approval files. Writing an approval without the owner's message breaks the protocol, and the harness cannot detect that.

Keep the whole campaign directory unchanged until the decision, including `artifacts/` and `harness-src/`. Every file in it is hashed again at each later step, and an added, missing or changed file is refused. Write reports somewhere else.

The witness step has no retry. If it fails partway, ask the owner before doing anything with its directory.

## Known limits

- The body and the in-sandbox runner share one user account. The design stops mistakes and accidental interference, and offers no protection against a body written to forge its own results.
- Seals and digests show change. They cannot show that a record was honest when it was sealed.
- A container shares its kernel with the virtual machine that hosts it.
- One author wrote the harness, its negative controls and the registration, so their agreement is weaker than independent review.
