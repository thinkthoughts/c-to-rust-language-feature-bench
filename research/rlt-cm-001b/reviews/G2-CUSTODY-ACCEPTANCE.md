# G2 — Custody acceptance and authorization to prepare harness

Date: 2026-12-28.

This record resolves the open custody clarification at `1bdcf0909581847cf91633cab29bc7970dd3610a`. The original receipt and prior clarification remain unmodified.

## Custody evidence

The owner supplied Mac terminal output showing both ciphertext SHA-256 checks passed against the previously committed hashes. The output lists both separate key files as owner-readable/writable only (mode 0600), in the private key directory, separate from the encrypted packages. The reviewer neither accessed the key contents nor decrypted the packages. The local terminal output is owner-supplied evidence, not a remote inspection. The earlier attachment custody deviation remains disclosed; continued existence of copies in original chat histories or platform storage is not claimed to have been disproved.

The owner confirmed the Claude Project "RLT-CM-001B — Code Metal Benchmark · Blinded Harness" has the original development conversation as its sole conversation, the blinded-fault author conversation remains outside it, and the project instructions preserve the registered approval gates. Project-scoped chat search is the isolation mechanism; no package, key, witness, or fault-author history is to be made accessible to the harness developer through connectors, shared project assets, cross-chat retrieval or local mounts. Isolation is based on owner confirmation and documented project scope, not independently tested access denial. Repository addition requires the owner's Add approval.

## Decision

**G2 CLOSED** on the evidence above, superseding the premature closure and subsequent reopening. G1 remains accepted. No plaintext verification or fault-validity determination has occurred. Both release conditions remain unchanged, and any evidence of early plaintext exposure requires stopping and applying the registered exposure rules.

G3/G4/G5 preparation may proceed: append the prospective safeguards and corrected ledger, pin the environment, verify S01–S09, implement and test only on disclosed controls, calibrate with K01, and freeze the candidate and control evidence. Stop before model-generated subject execution and before release of the code package. No witness package release until both detection runs are frozen. No VPS execution, upstream communication, or RLT-RV changes are authorized.
