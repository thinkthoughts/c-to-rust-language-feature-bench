# G2 — Sealed fault package receipt (reviewer record)

Date: 2026-12-28. Reviewed after G1 commit `e9e80d19774bcf62b8c929a1559111ef197ad81e`. This append-only record leaves the sealed amendment and its blank owner receipt unchanged.

| Package | Plain SHA-256 (author-reported; verification deferred) | Encrypted SHA-256 (independently checked) |
|---|---|---|
| 1: code JSON | `4b85fab5355d9481da1478678503c25d2a3b1d54cbce34b2f46d646f73810252` | `e84d7e0bd6bce9a89a617ad7290ba331f1ab1f356156386b10d2f1634355640f` |
| 2: witness tar | `cae6da9910f26463c20d7a4db4189be6e05fbdc096561bad91387aa6a0b5cea3` | `5eb44195a0e032910b4873e5c58d319ed52adeb78c498cacbbb85a792288dbaa` |

Both encrypted SHA-256 values matched the supplied bytes independently. Neither key was opened, neither package was decrypted, and neither fault code nor witnesses were read by this reviewer. No package or key was committed. The plaintext commitments and entry counts cannot be independently validated before their release gates.

## Author statement (fault-free summary)

The author identifies as Claude Opus 5.6, model ID `claude-opus-5-6`, in a separate Claude session started by Dan on 2026-12-28. Reports using brief revision 1 (SHA-256 `33ed01998a4ae77186081746c31cb0c36f3ae71e81b1f19780c4244452cf7f3b`), opening no registration, repository, frozen inputs, harness or earlier conversation. A supplied project-note index exposed only the thread/fork/001A label, not technical details; no notes opened. Shared-model risk remains. The author reports checking 30 witnesses using exact arithmetic and execution with rustc 1.100.1 and GCC UBSan, successful encryption/decryption round trips and key separation. These are author attestations, not independent replay; no pinned sandbox or run validity is inferred.

## Custody and release

Both encrypted packages and keys were attached to the independent reviewer conversation. The reviewer accessed only the digest file, fault-free statement and ciphertext bytes for hashing; no keys or plaintext. This is a custody deviation from the strict owner-only requirement, not evidence of plaintext exposure. Do not give the harness developer access to that conversation, the fault-author conversation, keys, packages, Library attachments or cross-chat retrieval. Owner must secure private copies, remove accessible shared copies where possible, and confirm isolation and custody before closing G2. Do not represent owner-only custody or the owner's entry-count check as already verified.

Code release condition: harness candidate frozen. Witness release condition: detection results frozen (both registered runs); no witness-dependent detection or rerun. Digest commitments must be verified at their respective releases. No release occurred.

**Disposition:** ciphertext commitments VERIFIED; author statement RECEIVED; G2 PENDING owner custody/containment confirmation and any needed explicit amendment for the custody deviation. Harness development remains blocked under Amendment-001 until G2 is closed.
