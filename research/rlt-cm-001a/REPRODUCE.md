# Reproducing the intake evidence

Use a separate checkout of the pinned upstream commit as `$UP`, and run from this directory.

```sh
git clone https://github.com/CodeMetalAI/c-to-rust-language-feature-bench "$UP"
git -C "$UP" checkout dc70c17f4e6ecbbe0a0169fa8ca546aeed7ccaab
python3 -I scripts/verify_manifest.py "$UP"            # pins and digests

pdftotext -layout "$UP/paper.pdf" /tmp/paper.txt
python3 -I scripts/reference_probe.py "$UP" evidence/reference_probe.json
python3 -I scripts/reanalyse.py "$UP" /tmp/paper.txt evidence
python3 -I scripts/feasibility.py "$UP" > evidence/feasibility.txt
python3 -I scripts/edition_check.py "$UP" > evidence/edition_check.json   # compiles only

# Upstream runner with synthetic candidates; no API key or model call
export PYTHONDONTWRITEBYTECODE=1; mkdir -p /tmp/probe
for m in empty exit7 const near wrong; do
  PATH="$PWD/scripts/shim:$PATH" python3 scripts/harness_probe.py "$UP" clang_$m $m /tmp/probe evidence/reference_probe.json
done
python3 scripts/harness_probe.py "$UP" gcc_empty empty /tmp/probe
```

Needs GCC, Clang, libatomic, `rustc`, poppler-utils, and Python packages `pyyaml`, `pydantic`, `openai`, `anthropic`. Versions used are in the manifest.

Undefined-behavior checks for `goto_1`:

```sh
F="$UP/c11_language_features_benchmark/statements/goto_1/goto_1.c"
clang -std=c11 -Wuninitialized -g "$F" -o /tmp/goto_1 && valgrind -q /tmp/goto_1
```

The reference probe uses a 5-second limit. Upstream uses 30 seconds. The only affected test is the non-terminating one.
