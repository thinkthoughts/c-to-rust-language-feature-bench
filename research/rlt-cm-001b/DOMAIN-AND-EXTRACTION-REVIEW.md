# RLT-CM-001B — Domain and extraction review

**Reviewer:** the registration author, working by a second method. **Independence: open.** A separate person or session must complete section 4 before execution.

## 1. C domains

**Method.** The proposed domains were written by reading the source. Here each operation and conversion was taken instead from the types in Clang's syntax tree. The absence of signed overflow was written as a formula, and Z3 5.5.0 searched for any input where that formula and the registered domain differ. It found none for all six functions. Results are in `frozen/domain_review.json`.

For `choose`, `chk` and `hmix` this query is trivial, because no operation can overflow. The argument in the table carries those three.

| Function | Operations that matter | Result |
|---|---|---|
| `choose` | `x & 1` on `int` | Defined for every `int` |
| `f1` | `x + 1` in `int` | Undefined only at `INT_MAX` |
| `chk` | Both `short` values promote to `int`, then `==` | Defined for every pair |
| `hmix` | Conversion to `unsigned`; unsigned shift, XOR, multiply and add; conversion back to `int` | Defined for every pair; unsigned arithmetic wraps |
| `cb0` | `long` XOR; narrowing to `int`; `+ 7` in `int` | Overflows for 7 values of the low 32 bits |
| `cb1` | `x * 3` in `long`; narrowing to `int`; `- 11` in `int` | Product must fit in `long`; then 11 narrowed values overflow |

**Registered `cb1` range:** −3,074,457,345,618,258,602 to 3,074,457,345,618,258,602, minus 15,748,213,419 values excluded by the final subtraction.

**Assumptions beyond the C standard.** Three points are implementation-defined in C11. GCC and Clang document the behavior used here:

1. converting an out-of-range value to `int` keeps the low 32 bits (`hmix`, `cb0`, `cb1`);
2. signed integers use two's complement, which fixes signed `&` and `^` (`choose`, `cb0`);
3. `short`, `int` and `long` are 16, 32 and 64 bits (LP64).

The domains are therefore "C11 plus these three documented choices", on the registered targets.

**State.** All six C functions read only their arguments and write nothing. `g_seed` and `gstore`, which appear in the same files, are untouched by them.

## 2. Extraction

**Method.** A tokenizer that recognises comments, strings and character literals located each function. Raw byte spans and digests are recorded. Nothing was compiled.

| Check | Result |
|---|---|
| Exactly one definition of the function in each file | 209 of 209 |
| Function is referenced elsewhere in its own file | 209 of 209; whether each reference executes was not established |
| Names used that are defined outside the function | None in 26 bodies |
| Primitive types shadowed in the file | None in 209 |
| File-level attributes that change arithmetic | None found |
| Parameter widths equal C widths | 26 of 26 |

**Parameter and result mapping**

| C | Rust | Comparison |
|---|---|---|
| `int` | `i32` | value |
| `long` | `i64` | value |
| `short` | `i16` | value |
| `chk` returns `int` 0 or 1 | returns `bool` | `false` = 0, `true` = 1 |

**What the harness must preserve**

- The recorded byte span is inserted unchanged. A wrapper in the same module calls it and converts the result to `i64`.
- Model-derived code sits in its own crate, compiled with the exact R1 or R2 flags, including `-F unsafe_code`. The C interface belongs to a separate harness crate.
- A panic is caught, recorded as a divergence and replayed alone.

**Limits.** Extraction shows behavior of the helper in isolation. The original program may call it on a small set of inputs only. Expressions that differ textually but mean the same remain separate bodies.

## 3. Points for the independent reviewer to challenge

1. Is `(int)(3x) ≥ INT_MIN + 11` the correct last condition for `cb1`, given that the subtraction happens in `int`?
2. Are the three implementation-defined choices acceptable as part of the oracle?
3. Does the `bool` to `int` mapping for `chk` favour the translation?
4. Does the tokenizer handle every one of the 179 files correctly?
5. Do the disclosed predictions in the registration follow from Rust's documented overflow rules?

## 4. Independent review record

| Field | Entry |
|---|---|
| Reviewer and relation to the author | OPEN |
| Date and commit reviewed | OPEN |
| Method | OPEN |
| Domains: accept or object, per function | OPEN |
| Extraction: accept or object, per function | OPEN |
| Objections and resolution | OPEN |
