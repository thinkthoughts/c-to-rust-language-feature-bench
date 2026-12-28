# RLT-CM-001B — Proposed registration

## Do accepted translations agree with C beyond the tested input?

**Status: PROPOSED, 2026-12-28. Approval pending.** This document authorizes no implementation or execution.

## 1. Question

Among published Rust translations that the benchmark accepted, do selected helper functions agree with their C originals across the whole registered input domain? How many planted faults does the benchmark's own rule detect, compared with this check?

The unit of claim is one helper function under one stated contract. Results will not be extended to whole programs, models or the benchmark as a whole.

## 2. Hypotheses

- **H-A:** at least one distinct accepted helper body disagrees with C on a defined input.
- **H-B:** exit-code matching detects fewer planted faults than the open-input check.

Finding full agreement for H-A is an equally reportable result.

## 3. Subjects

All accepted samples from both main runs in which the named Rust function exists with integer parameters.

| Function | Test | C signature | Accepted samples | Distinct bodies (approx.) |
|---|---|---|---:|---:|
| `hmix` | `declarations/fun_decl_2` | `int(int, int)` | 23 | 4 |
| `cb0` | `declarations/fun_decl_3` | `int(long)` | 30 | 7 |
| `cb1` | `declarations/fun_decl_3` | `int(long)` | 30 | 9 |
| `choose` | `declarations/fun_decl_1` | `int(int)` | 31 | 7 |
| `f1` | `conversions/lvalue_array_fun_c4` | `int(int)` | 58 | 1 |
| `chk` | `declarations/initialization_6` | `int(short, short)` | 37 | 1 |

Total: 209 samples and about 29 distinct bodies. **Distinct bodies are the unit of analysis**, because repeated samples are often identical. `f1` and `chk` have little variety and act mainly as positive controls.

**Selection disclosure.** The functions were chosen for integer-only parameters, a C body independent of global state, and extractability. Rust bodies were counted by script and have not been compared with C. Some Rust from `size_of_1`, `pointers_c8` and the constant-program cases was read during intake; none of it is a subject here.

## 4. Oracle and domain

The pinned C function is the oracle, on LP64 with two's-complement conversion as documented by GCC and Clang.

| Function | Defined domain | Inputs |
|---|---|---|
| `choose` | all `int` | all 2³² |
| `f1` | `x < INT_MAX` | all 2³² − 1 |
| `chk` | all pairs of `short` | all 2³² |
| `hmix` | all pairs of `int` | 256 × 256 boundary grid, plus 2²⁴ seeded pairs |
| `cb0` | `(int)(x ^ 0x13579) ≤ INT_MAX − 7` | boundary set, plus 2²⁴ seeded values |
| `cb1` | `3x` fits in `long`, and `(int)(3x) ≥ INT_MIN + 11` | boundary set, plus 2²⁴ seeded values |

The boundary sets, generator and seed are fixed in a pre-execution amendment. Before use, each C function must give identical results under GCC and Clang at `-O0` and `-O2`, with sanitizers clean across the registered inputs.

## 5. Outcomes

| Outcome | Meaning |
|---|---|
| `AGREES_EXHAUSTIVE` | Equal on every input of a fully enumerated domain |
| `AGREES_ON_SAMPLE` | Equal on every registered input; the remainder of the domain stays open |
| `DIVERGES` | A specific defined input gives a different value or a panic, confirmed by standalone replay |
| `NARROWED_DOMAIN` | The Rust parameter type cannot represent every C input; compared on the shared part and reported separately |
| `NOT_EXTRACTABLE` | The function cannot be isolated without changing its meaning |
| `INCONCLUSIVE` | Timeout, tool failure or unresolved C behavior |

`AGREES_ON_SAMPLE` is finite-test evidence and is never reported as equivalence. Return values are compared after conversion to a mathematical integer; `bool` maps to 0 and 1.

## 6. Planted faults

Five faults per function, 30 in total, written against a hand-made correct Rust body: constant return, changed operator, off-by-one constant, narrowed intermediate type, and one fault reachable only at a boundary. Each is registered with a witness input before execution.

Each fault is tested twice:

1. by the open-input check;
2. by the upstream rule, after insertion into an accepted full translation of the same test.

The upstream rule is reported without a stub detector, because the authors' detector is private.

## 7. Controls

| ID | Control | Expected |
|---|---|---|
| K01 | Hand-made correct Rust for each function | Agreement on all six |
| K02 | The 30 planted faults, open-input check | `DIVERGES` on all 30 |
| K03 | Fault visible only outside the defined domain | Agreement; the exclusion is recorded |
| K04 | Rust that panics on a defined input | `DIVERGES` |
| K05 | Rust that never returns | `INCONCLUSIVE` |
| K06 | Harness made to skip the comparison | Refused: comparison count differs from the registered count |
| K07 | Subject or C file changed by one byte | Refused by digest |
| K08 | Swapped argument order in the adapter | `DIVERGES` on asymmetric `hmix` |
| K09 | Constant program through the upstream rule | Accepted wherever intake D1 recorded acceptance |
| K10 | Second clean run | Identical canonical results |

K06 is the reachability control: every run must report the exact number of comparisons made.

## 8. Decision rules

- The experiment is valid when K01–K10 all match. Any mismatch is kept and reported, and subject results are then marked `INCONCLUSIVE`.
- **H-A supported:** one or more replayed `DIVERGES` among subjects.
- **H-B supported:** the upstream rule detects fewer of the 30 faults than the open-input check. Counts are reported without a significance test.
- A divergence is described as "accepted by the benchmark and different from C on input *x*". It assigns no fault to the benchmark's authors, whose rule makes no claim about other inputs.

## 9. Execution limits

- Model-generated Rust runs only in an authorized container: network off, non-root, read-only inputs, with CPU, memory and time limits.
- No model calls and no VPS use at the developer stage.
- Upstream files stay unchanged; new work lives under `research/`.
- Expected scale: one ordinary machine; exact time and disk budgets are measured in the amendment.

## 10. RLT-RV relationship

- The experiment produces finite execution evidence for comparative verification (the RLT-RV-004 capability), reported separately from proof evidence.
- It supplies a practical example for RV-DEV-004 (failure propagation) and RV-DEV-013 (contract and execution correspondence). It changes neither requirement's status.
- Accepted RLT-RV code, frozen candidates and holds stay as they are.
- A Lean statement for one helper would need its own later registration.

## 11. Stages

1. Owner approves this registration.
2. A pre-execution amendment fixes container digest, compilers, seed, boundary sets, faults, witnesses and subject digests.
3. Developer run, frozen with evidence.
4. Independent acceptance on a separate environment.
5. Separate decision on any upstream communication.

## 12. Decisions requested

1. Approve, amend or decline this question and the six functions.
2. Confirm that model-generated Rust may run in the container described in section 9.
3. Choose who writes the planted faults. An author separate from the harness developer gives stronger evidence; otherwise the shared authorship is disclosed.
4. Confirm that the full retesting preprint (arXiv 2611.23839) is to be read before approval, since it may narrow the novelty.
