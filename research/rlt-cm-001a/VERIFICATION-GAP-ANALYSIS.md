# RLT-CM-001A — Verification gap analysis

**D** marks a behavior demonstrated from the pinned repository or by a probe in `scripts/`. **H** marks a hypothetical risk with no observed instance. A demonstrated gap concerns the evidence a verdict carries; it makes no claim about intent or about the overall value of the benchmark.

## 1. What a pass establishes

For test *T*, C program *P* and Rust candidate *Q*, a pass establishes that, in one recorded environment:

1. *P* compiled and terminated within 30 seconds;
2. *Q* compiled with unsafe code forbidden and terminated within 30 seconds;
3. both returned the same exit code;
4. their stdout strings were more than 90% similar (identical in every published pass);
5. the configured stub detector raised no flag.

**What remains open after a pass:**

- agreement on any other input or initial state;
- agreement of individual helper functions, or of intermediate values;
- whether *Q* contains the named C feature or an equivalent of it;
- whether the C result is guaranteed by the standard or specific to one toolchain;
- behavior on stderr, resource use, overflow and concurrency.

**A structural limit.** Because every program is closed, each terminating reference has one observable result. A constant program that emits that result satisfies conditions 1–4 for every such test whose exit code Rust can reproduce. Preservation of the computation must therefore come from condition 5 or from additional evidence.

## 2. Demonstrated findings

### D1. The public harness accepts an empty program on 114 of 131 tests

| Candidate | Toolchain for C | Accepted |
|---|---|---:|
| `fn main() {}` | Clang (closest to the paper) | 114 / 131 |
| `fn main() {}` | GCC 13 | 111 / 131 |
| Constant copying the reference's exit and output | Clang | 129 / 131 |
| Always exit 7 (negative control) | Clang | 0 / 131 |

The public stub detector always returns false, as its docstring and the README state. The paper's scores used a private detector, so **the 114 figure describes the public artifact and is separate from the published scores.**

### D2. Published accepted results include constant programs

28 accepted samples have a `main` that is empty or contains only `exit(k)`: 12 at temperature 0.2 and 16 at 0.8. All come from Grok Code Fast 1. Paths and digests are in `evidence/reanalysis.json`.

Example: `expressions/rel_op_c4` tests pointer comparison; sample 2 at temperature 0.2 is `fn main() { std::process::exit(0); }`.

The paper lists literal-only returns among the patterns its detector checks, so these are missed detections relative to that description.

**Effect on scores is small.** Removing them lowers that model from 58.6% to 56.8% at 0.2, and from 58.3% to 55.9% at 0.8. One Table III test result (`pointers_c8`) rests on such a sample alone.

A broader search found 48 accepted samples (20 and 28) with no branch, loop or assertion. Some still perform relevant typed operations, so only the 28 are classified as constant.

### D3. Four references contain undefined behavior

| Test | Cause | Evidence |
|---|---|---|
| `expressions/simple_asgn_3` | Writes through a pointer to a `const` object | Outcome changes: GCC `-O0` returns 1; GCC `-O2` and Clang return 0 |
| `statements/goto_1` | `goto` enters a `for` body past `int i = 0`; `i` is then read | Clang `-Wuninitialized`; Valgrind reports a jump on uninitialised data |
| `declarations/function_specifiers_2` | Unbounded increment of a signed `int` | UBSan: signed integer overflow |
| `declarations/initialization_4` | Reads `p[4]` through a pointer to the first element of a 3-element row | Reading of C11 §6.5.6 and Annex J.2. Sanitizers stay silent, so this item needs a second reader |

A reference with undefined behavior gives no standard-backed oracle for a translation.

### D4. Sixteen references do not exit 0

One runs forever, one aborted on the authors' platform (`-6`), and 14 return the number of one of their own checks. The published `source_exit_code` fields record this. Clang reproduces all 16 here; GCC differs on the atomic test, returning 0.

The runner treats the actual exit as ground truth, which is consistent with the paper's behavior-matching rule. The difficulty is interpretive: a model that translates the evident intent and returns 0 is marked wrong. In `type_def_3`, all 40 compiling candidates at 0.2 returned 0 while the reference returned 1.

### D5. The six "failed by every model" tests have competing explanations

Dispositions at temperature 0.2, 60 samples per test:

| Test | Reference | Candidates | Competing explanation |
|---|---|---|---|
| `function_specifiers_2` | Runs forever | 17 also ran past the limit; 23 panicked | **Every candidate is rejected:** a timeout leaves similarity undefined, so the match condition stays false |
| `c11-atomic-exec-3` | Aborts under Clang; exits 0 under GCC 13 | 7 compiled, all exit 0 | The reference fails its own check on that toolchain. Cause undetermined |
| `lvalue_array_fun_c3` | Returns 8 | 29 of 32 compiled exit 0 | The test's own string-literal check fails |
| `lvalue_array_fun_c3_b` | Returns 8 | 28 of 37 compiled exit 0 | Duplicate of the row above |
| `type_def_3` | Returns 1 | 40 of 40 compiled exit 0 | Storing 31 in a 5-bit plain-`int` field is implementation-defined |
| `size_of_1` | Returns 0 | 28 compiled, all with matching exit and output | Rejected **only** by the stub detector, for having one function where C has two |

The rejections in rows 2–5 are correct under exit-code matching. The unresolved part is attributing them to feature difficulty.

### D6. Reference outcomes depend on the toolchain

Three tests differ across the compilers tried: `simple_asgn_3`, `c11-atomic-exec-3`, and `scope_of_macro_3`, which GCC 13 rejects because an initializer is not constant. A Linux GCC user therefore scores against a different oracle from the paper's.

### D7. The similarity threshold accepts different output

For `array_subscripting`, a program printing `PASS!` passes against `PASS` (ratio 0.909). A program printing `FAIL` is rejected. **Published effect: none.** Every accepted sample had identical stdout.

### D8. Part of the acceptance rule is private

At temperature 0.2, the detector alone rejected 75 samples that matched on exit and output; at 0.8, 63. Recorded reasons are almost all a drop in function count below 75%. Inlining a helper in idiomatic Rust would trigger the same rule, so both false alarms and misses need measurement.

### D9. A small Rust-edition effect

The runner calls `rustc` with no edition, which selects 2015, and the prompt leaves this unstated. Of 66 failed samples whose compiler message mentions editions, 10 compile under 2021 and fail under 2015 with `rustc` 1.100.1. Out of 8,413 rejected compilations this is minor, and it is a lower bound.

### Label check pending

`eq_op_c3` is tagged relational although its section is §6.5.9 (equality). `rel_op_c6b` and `rel_op_c7` test `==` and `!=` and are tagged equality, but cite §6.5.8. This affects row assignment only and should be confirmed against the C11 text.

## 3. Hypothetical risks

| ID | Risk | Why it is only a risk |
|---|---|---|
| H1 | Exit codes are reduced to 8 bits, so distinct values could coincide | No reference returns a value outside 0–255 |
| H2 | Invalid UTF-8 is replaced before comparison, so different bytes could compare equal | No test prints such bytes |
| H3 | Differences on stderr go unseen | No test is designed around stderr |
| H4 | Accepted helpers may differ from C on inputs the test never uses | Plausible and unmeasured; subject of the proposed experiment |
| H5 | C11 examples may appear in training data | No evidence gathered |
| H6 | Generated programs run without a sandbox | Operational concern; no incident known |
| H7 | Clean sanitizer runs may miss other undefined behavior | Three of the four D3 cases were missed by GCC's sanitizers |

## 4. Specification correspondence gaps

Three links separate a pass from the claim "this C feature is translated correctly":

1. **C11 text → test.** An example is adapted by hand. Descriptions state intent, and no record ties each check to a rule in the standard.
2. **Test → observed behavior.** D3, D4 and D6 show places where intended, actual and standard-guaranteed behavior separate.
3. **Observed behavior → feature.** A pass lacks evidence that the feature was exercised in Rust (D1, D2), and a failure may come from another construct (C08).

## 5. Verification opportunities

| Method | Fit | Suggested use |
|---|---|---|
| **Differential testing** | High | Call helper functions on many inputs inside the C-defined domain. 23 tests contain helpers with integer-only parameters and accepted Rust counterparts. |
| **Mutation testing** | High | Plant faults in accepted Rust and measure how many each oracle catches. This gives the benchmark's verdict a measured strength. |
| **Bounded equivalence** | Medium | Exhaustive enumeration already settles single 32-bit arguments. For wider inputs, CBMC and Kani are natural tools; both would need to be installed and pinned. |
| **Lean formalization** | Later, narrow | (a) A short theorem that closed-program matching accepts a constant program. (b) `BitVec` equivalence for one helper. If `bv_decide` is used, its compiler-trust axiom must be disclosed under RV-DEV-013. |
| **Full C or Rust semantics in Lean** | Low | Far larger than this question needs. |

[VERT](https://arxiv.org/pdf/2404.18852) already combines property testing and bounded checking for Rust translation. The retesting preprint reports that some of its bounded passes had an unreachable assertion. **Reachability controls are therefore mandatory** in any bounded check proposed here.

## 6. Reusable techniques from PRECiSA and ReFlow

Both tools target floating-point round-off in PVS-specified programs, so the transfer is one of design. Code is under NASA's NOSA 1.3 license and none is copied.

| Technique | Use in RLT-CM |
|---|---|
| The analyzer emits a certificate that a separate checker validates | Let tools search for counterexamples, and check each one by plain replay |
| Input ranges are an explicit file (`example.input`) | Register each function's input domain before execution |
| ACSL contracts relate the C code to its specification, function by function | Compare functions through stated contracts, instead of whole-program exits |
| Instrumented code warns when real and floating-point control flow may diverge | Give undefined-behavior and out-of-domain inputs their own outcome, separate from pass and fail |

Pins: PRECiSA `2626ba151a2915d7b148ff90ccfff5e1f764d948` (v4.2.0); ReFlow `6e4ea6a2a2ea1745bed99bdcd6dd1b91c4c3d615`.
