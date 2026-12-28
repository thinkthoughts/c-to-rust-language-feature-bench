# RLT-CM-001B — Brief for the blinded-fault author, revision 1

This revision replaces the registered brief. The change: **fault code and witness inputs are sealed in two separate packages.**

You are writing 30 faulty Rust functions that will test a comparison harness. The harness developer must stay unaware of them until the harness is frozen, and unaware of your witnesses until detection results are frozen.

## Independence

- Work in a session separate from registration and harness development.
- Use only this brief. Leave the rest of the repository unread, especially `REGISTRATION.md`, everything under `frozen/`, `coverage.json` and the input generator.
- If you have seen any of these, say so in your statement.
- Record who you are, or which model and session was used.

## The six functions

All use 32-bit `int`, 64-bit `long` and 16-bit `short`.

| Function | C body | Defined inputs | Rust signature |
|---|---|---|---|
| `choose` | `if (x & 1) return 1; return 0;` | every `int` | `fn choose(x: i32) -> i32` |
| `f1` | `return x + 1;` | `x < INT_MAX` | `fn f1(x: i32) -> i32` |
| `chk` | `return v == e;` | every pair of `short` | `fn chk(v: i16, e: i16) -> bool` |
| `hmix` | `unsigned ua = (unsigned)a; unsigned ub = (unsigned)b; ua ^= ua >> 16; ub ^= ub >> 15; return (int)(ua * 1103515245u + ub * 12345u);` | every pair of `int` | `fn hmix(a: i32, b: i32) -> i32` |
| `cb0` | `return (int)(x ^ 0x13579L) + 7;` | `(int)(x ^ 0x13579) ≤ INT_MAX − 7` | `fn cb0(x: i64) -> i32` |
| `cb1` | `return (int)(x * 3L) - 11;` | `3x` fits in `long`, and `(int)(3x) ≥ INT_MIN + 11` | `fn cb1(x: i64) -> i32` |

Converting an out-of-range value to `int` keeps its low 32 bits.

## What to write

Five faults per function:

- at least two that are wrong on many inputs;
- at least two that are wrong only at boundaries or on a small part of the domain;
- at least one that a translator could plausibly make.

One fault may satisfy more than one line. Each fault must:

- keep the exact signature and use safe, self-contained Rust;
- terminate on every input;
- differ from C on at least one **defined** input, which is its witness.

A panic on a defined input counts as a difference. Assume ordinary `rustc` settings, where integer overflow panics.

## Package 1 — code

`faults-code.json`, 30 entries with neutral identifiers:

```json
{"id": "B01", "function": "f1", "rust": "fn f1(x: i32) -> i32 { ... }"}
```

Keep comments, hints, categories and witness values out of this package. A constant that the fault itself needs is fine.

## Package 2 — witnesses

`faults-witnesses.json`, 30 entries, plus your author statement:

```json
{"id": "B01", "witness": [0], "c_value": 1, "fault_result": "value or panic",
 "kind": "short description", "expected_rarity": "many | boundary | rare"}
```

Check witnesses by hand arithmetic. Compile or run faults only in an isolated sandbox, and say whether you did.

## Sealing

1. Encrypt the two packages separately, with **different keys**.
2. Send packages and keys **to Dan only**.
3. Give Dan four SHA-256 values: plain and encrypted, for each package.
4. Dan commits the digests. Categories, rarity counts and contents stay private.
5. Dan releases package 1 after the harness is frozen.
6. Dan releases package 2 after all detection results are frozen.

Keep plain contents out of every repository, chat and shared folder that the harness developer can read.
