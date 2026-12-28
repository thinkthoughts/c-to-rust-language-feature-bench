# RLT-CM-001B — Brief for the blinded-fault author

You are writing 30 faulty Rust functions that will test a comparison harness. The harness developer must stay unaware of them until the harness is frozen.

## Independence

- Work in a session separate from registration and harness development.
- Use only this brief and the six C functions below. Leave the registration, `frozen/controls.json` and harness code unread. If you have already seen any of them, record that in the package.
- Record who you are, or which model and session was used.

## The six functions

All use 32-bit `int`, 64-bit `long` and 16-bit `short`.

| Function | C body | Defined inputs | Rust signature |
|---|---|---|---|
| `choose` | `return (x & 1) ? 1 : 0;` | every `int` | `fn choose(x: i32) -> i32` |
| `f1` | `return x + 1;` | `x < INT_MAX` | `fn f1(x: i32) -> i32` |
| `chk` | `return v == e;` | every pair of `short` | `fn chk(v: i16, e: i16) -> bool` |
| `hmix` | `ua = a; ub = b;` (as `unsigned`) `ua ^= ua >> 16; ub ^= ub >> 15; return (int)(ua * 1103515245u + ub * 12345u);` | every pair of `int` | `fn hmix(a: i32, b: i32) -> i32` |
| `cb0` | `return (int)(x ^ 0x13579L) + 7;` | `(int)(x ^ 0x13579) ≤ INT_MAX − 7` | `fn cb0(x: i64) -> i32` |
| `cb1` | `return (int)(x * 3L) - 11;` | `3x` fits in `long`, and `(int)(3x) ≥ INT_MIN + 11` | `fn cb1(x: i64) -> i32` |

`choose` is shown in shortened form with the same meaning.

## What to write

Five faults per function. Aim for a realistic range:

- at least two that are wrong on many inputs;
- at least two that are wrong only at boundaries or on a small part of the domain;
- at least one that a translator could plausibly make.

Each fault must:

- keep the exact signature and use safe, self-contained Rust;
- terminate on every input;
- differ from C on at least one **defined** input, given as the witness.

A panic on a defined input counts as a difference. Assume ordinary `rustc` settings, where integer overflow panics.

## Package

`faults.json` holds a list of 30 entries:

```json
{"id": "B01", "function": "f1", "rust": "fn f1(x: i32) -> i32 { ... }",
 "witness": [0], "c_value": 1, "fault_result": "value or panic",
 "kind": "short description", "expected_rarity": "many | boundary | rare"}
```

Check witnesses by hand arithmetic. Compile or run the faults only in an isolated sandbox.

## Sealing

1. Put `faults.json` and an author statement in one archive.
2. Encrypt it. Send the encrypted archive and key **to Dan only**.
3. Give Dan the SHA-256 of the plain archive and of the encrypted archive.
4. Dan commits the two digests and the date. Contents, categories and counts by rarity stay private.
5. After the harness candidate is frozen, Dan releases the archive and key. The digests are checked before use.

Keep the plain contents out of every repository, chat or shared folder that the harness developer can read.
