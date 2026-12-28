# RLT-CM-001A — Research intake

**Date:** 2026-12-28 · **Status:** intake complete, stopped at the registration approval gate · **Branch:** `rlt-cm-001a`
Independent RLT research. Upstream authors have been neither contacted nor asked to endorse this work.

## 1. Result in brief

The benchmark is a useful, well-organised set of small C11 programs with unusually complete raw results: 15,720 main-run samples are committed, and every aggregate checked here reproduces exactly. Its acceptance rule observes one execution of a closed program, almost always through one exit code. That supports the claim "the translation reproduced this program's exit status and output once". Agreement on other inputs, and preservation of the named feature, need further evidence.

Three observations matter most for RLT-RV:

1. An empty Rust program passes 114 of 131 tests in the public harness, whose stub detector is a placeholder.
2. The published results, produced with the authors' private detector, still contain 28 accepted translations whose `main` is only a constant exit.
3. The reference program itself exits nonzero, aborts or runs forever in 16 of 131 tests. Four references contain undefined behavior.

## 2. Pins

| Item | Value |
|---|---|
| Upstream | `CodeMetalAI/c-to-rust-language-feature-bench` |
| Commit | `dc70c17f4e6ecbbe0a0169fa8ca546aeed7ccaab` (2026-09-18, "Fix broken link") |
| Tree | `0d701fb0e6f1ca87eb7829d7863b182e6ab4af4d` |
| Fork `main` | the same commit; rechecked 2026-12-28 |
| Paper | `paper.pdf`, SHA-256 `ccd2da63356142e0fc9381ad69882fc9c9464380b87d1c02919c5fc7726a90d4` |

Full pins, file digests and tool versions are in [SOURCE-MANIFEST.json](SOURCE-MANIFEST.json).

## 3. Paper

- **Title:** *Can Feature-Level Tests Predict LLM-Based C-to-Rust Translation Reliability?*
- **Authors:** Ariel E. Kellison, Laura Titolo, Ayon Basumallik, Niranjan Hasabnis, Cole Hunter, Chris Ladden, Tom Yotam (Code Metal, Boston).
- **Version:** 8 pages; PDF created 2026-09-18.
- **Venue: unresolved.** The page header reads "Formal Methods in Computer-Aided Design 2021" and the DOI is blank, which looks like template text. One web search found a citation of the paper as a 2026 Code Metal work, and no separate proceedings or arXiv record.
- **Licenses:** the repository carries the MIT license; the PDF states CC BY 4.0. Five tests list the GCC test suite as author, and their upstream license terms remain to be checked before any redistribution outside this fork.

## 4. Method as published

1. Tests are adapted from examples and prose in Clause 6 of C11. Each is a complete program with fixed data.
2. A model receives the C source and a prompt asking for safe Rust with the same stdout and exit code.
3. Twelve models are sampled five times per test, at temperatures 0.2 and 0.8.
4. The Rust is compiled with plain `rustc -F unsafe_code` and run once with a 30-second limit.
5. A sample passes when exit codes are equal, stdout similarity is above 0.9, and the stub detector is silent.
6. A test counts as passed for a model when any of the five samples passes.

Reported environment: macOS 15.7.3 on Apple M4 Max, Apple Clang 17.0.0 through the `gcc` driver, `rustc` 1.91.0-nightly (2025-09-09).

## 5. Inventory

The repository holds 133 programs: 131 benchmark tests covering 46 features, and 2 combined programs used in the paper's case study. This explains the README's 133 and the paper's 131. Per-case data is in [evidence/case_inventory.csv](evidence/case_inventory.csv).

| Category | Tests | Features |
|---|---:|---:|
| Concepts §6.2 | 1 | 1 |
| Conversions §6.3 | 15 | 3 |
| Lexical elements §6.4 | 1 | 1 |
| Expressions §6.5 | 44 | 19 |
| Declarations §6.7 | 51 | 14 |
| Statements §6.8 | 7 | 4 |
| External definitions §6.9 | 4 | 2 |
| Preprocessing §6.10 | 8 | 2 |

Properties relevant to verification:

- Every program is closed: a search found no command-line, file, environment, clock or random input.
- One of the 131 tests prints anything (`expressions/array_subscripting`, which prints `PASS`). The other 130 communicate through exit status alone.
- Checks are usually written as `if (observed != expected) return k;`.
- The median test has 26 non-blank, non-comment lines, matching the paper.

**Translation procedure.** Translation is done by a model prompt; the repository contains no translator. `test_runner/runner.py` handles prompting, extraction, compilation, execution and comparison.

**Committed runs.**

| Run | Purpose | Samples |
|---|---|---:|
| `2026-05-06T18-03-03` | temperature 0.2 | 7,860 |
| `2026-05-10T00-24-35` | temperature 0.8 | 7,860 |
| `2026-05-11T22-01-24` | combined-program case study | 300 |

## 6. What was run here

- All 133 C references, under GCC 13.3 and Clang 18.1 at `-O0` and `-O2`, GCC with address and undefined-behavior sanitizers, and GCC with `-pedantic-errors`.
- The unmodified upstream runner, with five kinds of synthetic candidate in place of a model.
- A read-only recomputation over the committed results. Edition checks compiled 66 published Rust files. **No model-generated program was executed.**

These are exploratory intake probes on Linux x86-64, performed before registration. They are inputs to the registration and carry no acceptance status.

## 7. Related work that affects novelty

A recent preprint, *Re-Testing LLM-Based C-to-Rust Translations Against Their Original C* ([arXiv 2611.23839](https://arxiv.org/pdf/2611.23839)), retests eleven released systems with boundary inputs, an undefined-behavior filter and planted bugs. It was read here through an automated summary, which found no mention of the Code Metal benchmark. General differential retesting is therefore already covered. The open contribution is narrower: how much a **feature-conformance** benchmark's pass verdict tells us. The full preprint should be read before registration is approved.

## 8. PRECiSA and ReFlow

Reviewed from repository documentation only; neither was built. Transferable techniques are in [VERIFICATION-GAP-ANALYSIS.md](VERIFICATION-GAP-ANALYSIS.md), section 6.

## 9. Documents

- [CLAIMS-INVENTORY.md](CLAIMS-INVENTORY.md)
- [VERIFICATION-GAP-ANALYSIS.md](VERIFICATION-GAP-ANALYSIS.md)
- [PROPOSED-REGISTRATION.md](PROPOSED-REGISTRATION.md)
- [REPRODUCE.md](REPRODUCE.md)
