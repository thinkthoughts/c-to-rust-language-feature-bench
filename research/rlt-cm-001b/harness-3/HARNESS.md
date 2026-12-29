# RLT-CM-001B harness, candidate 3

Compares a Rust helper body with its C original on the registered inputs, inside a verified sandbox. Amendment-003 explains what changed since candidate 2, which is kept in `../harness/`.

| Path | Role |
|---|---|
| `environment.json`, `image/` | Pins, Dockerfile, locked package list, rebuild script; same image as candidate 2 |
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
harness-3/image/build.sh CONTEXT_DIR                      # must print the digest in environment.json
mkdir STREAMS && python3 -I tools/freeze_inputs.py STREAMS | cmp - frozen/inputs.json
python3 -I harness-3/src/freeze.py check
python3 -I harness-3/tests/negatives.py                   # needs no container
python3 -I harness-3/tests/selftest.py DIR STREAMS
python3 -I harness-3/tests/rehearsal.py DIR STREAMS
python3 -I harness-3/src/harness.py segment controls --campaign C --run 1 --streams STREAMS     # then --run 2
python3 -I harness-3/src/report.py k10 C controls
```

Needs Docker, Python 3.12 and `numpy==2.5.3` for the streams. The image digest is only comparable in a containerd image store.

## Closed stages

Order inside each run: `controls`, `subjects`, `disclosed-public`, `blinded`, `blinded-public`. After both runs: `freeze-detection`, `witness`, then `report.py decide`.

Each `--approval FILE` holds one approval that the owner has already given:

```json
{"gate": "subject-execution", "candidate_sha256": "digest of candidate-3/CANDIDATE.json", "approved_by": "owner",
 "owner_words": "exact quotation", "source_message": "where the owner wrote it"}
```

The witness approval also needs `"detection_freeze_sha256"`. `blinded-public` needs two approval files. Writing an approval without the owner's message breaks the protocol, and the harness cannot detect that.

A campaign directory must keep `run1/blinded/artifacts/` until the witness step, because the frozen fault programs are replayed from there.

## Known limits

- The body and the in-sandbox runner share one user account. The design stops mistakes and accidental interference, and offers no protection against a body written to forge its own results.
- Seals and digests show change. They cannot show that a record was honest when it was sealed.
- A container shares its kernel with the virtual machine that hosts it.
- One author wrote the harness, its negative controls and the registration, so their agreement is weaker than independent review.
