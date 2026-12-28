# RLT-CM-001B harness

Compares a Rust helper body with its C original on the registered inputs, inside a verified sandbox.

| Path | Role |
|---|---|
| `environment.json`, `image/` | Pins, Dockerfile, locked package list, rebuild script |
| `src/sandbox.py` | The only sandbox definition; used by probes and cells |
| `probes/` | S01–S09, each with a control that shows the probe can detect success |
| `src/driver.c` | Comparison loop, counts and fingerprint |
| `src/prefix.c` | Independent fingerprint of the frozen inputs |
| `src/bridge.rs` | Catches panics and passes values between C and Rust |
| `src/incell.py` | Runs inside the sandbox: compile, run, replay. Decides nothing |
| `src/core.py` | Refusals, release lock, verdict and hypothesis rules |
| `src/harness.py` | Stages and evidence |
| `src/public.py` | Unmodified public benchmark runner with fixed programs |
| `src/report.py` | K10, ledger, projection and final decisions |
| `src/freeze.py` | Candidate manifest |
| `tests/` | Tests on hand-written code only |

## Rebuild and test

```sh
harness/image/build.sh CONTEXT_DIR            # must print the digest in environment.json
mkdir STREAMS && python3 -I tools/freeze_inputs.py STREAMS | cmp - frozen/inputs.json
python3 -I harness/tests/selftest.py RUN STREAMS
python3 -I harness/src/freeze.py check
python3 -I harness/src/harness.py controls RUN1 --streams STREAMS     # again for RUN2
python3 -I harness/src/report.py k10 RUN1 RUN2
```

Needs Docker, Python 3.12 and `numpy==2.5.3` for the streams. If Docker stores images in its older format, the digest must be compared by pulling or loading the image into a containerd store.

## Closed stages

`subjects`, `disclosed-public`, `blinded`, `blinded-public` and `witness` stop unless `--approval FILE` gives:

```json
{"gate": "subject-execution", "candidate_sha256": "digest of candidate/CANDIDATE.json", "approved_by": "owner",
 "owner_words": "exact quotation", "source_message": "where the owner wrote it"}
```

| Stage | Gate | Also needs |
|---|---|---|
| `subjects`, `disclosed-public` | `subject-execution` | |
| `blinded`, `blinded-public` | `code-package-release` | `--package`, matching the committed digest |
| `witness` | `witness-package-release` | `--package` (tar), `--code-package`, `--detection RUN1 RUN2`, and both `canonical.json` digests in the approval under `detection_results_sha256` |

The record states an approval that the owner already gave. Writing one without the owner's message breaks the protocol.

## Known limits

- The body and the in-sandbox runner share one user account. The design stops mistakes and accidental interference, and offers no protection against a body written to forge its own results.
- A container shares its kernel with the virtual machine that hosts it.
- `driver.c`, `prefix.c` and the integer model in `core.py` have one author, so their agreement is weaker than independent review.
