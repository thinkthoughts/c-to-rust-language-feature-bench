# G1 — Independent domain and extraction review (ChatGPT)

**Date:** 2026-12-28  
**Reviewer:** ChatGPT, separate from the Claude registration-author session; this conversation previously recommended registration safeguards, and had seen the author's proposed domains, predictions and briefs. This is an independent second review of the frozen source and arithmetic, not a blind review, not a human review, and not independent model-authorship of the broader research design. No blinded fault package was received or examined.

**Reviewed registration:** `fde5e73a21d96914042cc5719449e83ecd3e47f5`  
**Reviewed Amendment-001:** `5077a1d961d80eaa3d4dceeb601dc6e7c6297e7c`  
**Upstream:** `dc70c17f4e6ecbbe0a0169fa8ca546aeed7ccaab`

## Method

Retrieved the frozen subject inventory, all 179 distinct listed target.rs files, five original C files (six distinct functions), and 52 result.json files through GitHub at the registration pin. Used a separately written Python byte-level lexical inspection, not the registration author's extractor or solver. Verified SHA-256 of original files and recorded spans, located one function definition per file/name independently by token and balanced-brace scanning, compared the exact normalized token sequences and class hashes, counted class membership, checked lexical scope and relevant context, and confirmed match=true by sample_index for each listed observation. Examined all 26 representative bodies and independently derived domains and prediction arithmetic. No model-derived code was compiled or executed; no experiment harness was built. The lexical check is tailored to the actual simple helper bodies, not a full Rust parser or a formal equivalence proof. This checks every listed subject and its acceptance record; it does not independently enumerate the full 6,065-accepted-sample universe to prove selection completeness.

| Function | Domain | Extraction | Observations | Classes | Reason |
|---|---|---|---:|---:|---|
| choose | ACCEPT | ACCEPT | 31 | 4 | Bitwise parity of signed int under two's complement; helpers use only x. Three nested Rust fn definitions in main were manually inspected and are capture-free, with no relevant outer bindings. |
| f1 | ACCEPT | ACCEPT | 58 | 1 | x+1 defined except INT_MAX; no nonlocal dependency. |
| chk | ACCEPT | ACCEPT | 37 | 1 | short arguments promote to int; equality always defined; Rust bool corresponds exactly to C result 0 or 1. |
| hmix | ACCEPT | ACCEPT | 23 | 4 | Unsigned 32-bit shifts and arithmetic are defined; final signed conversion follows the pinned implementation model. |
| cb0 | ACCEPT | ACCEPT | 30 | 7 | XOR is representational; low 32-bit narrowing followed by signed +7 is defined iff narrowed value <= INT_MAX-7. |
| cb1 | ACCEPT | ACCEPT | 30 | 9 | 3x must fit in signed 64-bit long; narrowed value must be >= INT_MIN+11 before signed subtraction. |

All 209 file/span digest and token-class membership checks match; 209/209 listed published sample acceptance records match; 26 classes across 179 Rust files. All six C spans, digests and text match. Distinct raw span counts (hmix, cb0, cb1, choose, f1, chk) are 4, 7, 9, 7, 2, 1 respectively; the differing raw formatting explains why token classes are fewer for choose and f1. Other inspected local traits and aliases relate to surrounding function-pointer tests, not the helpers' primitive arithmetic. No relevant primitive-type shadowing or immediately preceding helper attribute was found.

The registered three implementation choices (LP64 widths, two's complement, and narrowing via low bits) are accepted as an explicit target-specific oracle, not portable ISO C semantics. GCC's implementation-defined integer conversion documentation supports that interpretation: https://gcc.gnu.org/onlinedocs/gcc/Integers-implementation.html . The actual pinned compiler/ABI choices must still be confirmed by the registered oracle controls. The bool mapping is fair because C equality yields exactly integer 0 or 1.

## Independent cardinalities and disclosed predictions

- choose: 2^32; f1: 2^32-1; chk: 2^32; hmix: 2^64.
- cb0: XOR permutes low-32-bit residues, and exactly seven narrowed values overflow on +7; each residue has 2^32 high-bit assignments. Domain size = 2^64-7*2^32.
- cb1: inclusive x range -3074457345618258602 through 3074457345618258602. Multiplication by 3 is invertible modulo 2^32. For each of eleven disallowed low-bit results, count congruent x in that interval using floor differences; 15,748,213,419 exclusions, leaving 6,148,914,675,488,303,786. Matches registration.
- hmix at (144,616): wrapped multiplication terms are 4,287,372,624 and 7,604,520; sum 4,294,977,144 exceeds UINT32_MAX, wrapping to 9,848. Classes hmix-03 and hmix-04 use unchecked syntax + on these terms; expected panic under R1 and wrapping agreement under R2.
- cb1 at -715827883: C long product -2147483649; narrowing yields 2147483647; subtraction returns 2147483636. Class cb1-07 performs signed i32 multiplication before narrowing and therefore expects overflow panic in R1; under wrapping arithmetic it agrees. The other 23 frozen token classes are consistent with the registered agreement predictions by static reading. These are predictions, not observed runtime results. Rust Reference: https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html#integer-overflow .

## G1 disposition

**ACCEPT all six domains and all six extraction correspondences, within the registered explicit compiler/ABI model and isolated-helper scope.** G1 static review is complete. The three nested choose definitions are a disclosed contextual detail, not an extraction objection. This does not establish runtime equivalence, full-program/feature correspondence, or independent acceptance. Runtime controls and G2–G5 remain required. Preserve the original blank amendment record and manifest; this new review is an append-only record referring to the sealed registration and amendment.

## Amendment wording notes (separate from G1)

A, B and C are accepted in principle. Explicitly require the original requested same-count skip-and-duplicate negative control (in addition to K06's existing missing-comparison case) and update the ledger accordingly before implementation. The fingerprint is a diagnostic, not proof against arbitrary faulty or dishonest consumption. B4's "certain" detection is conditional on a valid witness, successful complete replay and functioning harness. Also preserve the distinction between no observed divergence in the frozen sampled sets and disproving a universal claim over their untested domains; H-A can only be rejected over the registered tested sets, not the full mathematical domains when sampled. Confirm owner-held digests only, and keep code and witness keys separate. No authorization to begin harness development is given by this review.
