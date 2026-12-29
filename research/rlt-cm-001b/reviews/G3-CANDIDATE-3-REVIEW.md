# RLT-CM-001B — Candidate 3 independent review (G3)

Date: 2026-12-29. Reviewed pin: `01b47557872a8e633b5a6246b9aa5d1d36d1b692`.

**Disposition: HOLD.** Static/host-only review, not independent Docker acceptance. No release gate opens. No benchmark subject or model-generated host was compiled or executed, neither blinded package nor key was accessed, and no VPS was used. Reviewer is ChatGPT, separate from the Claude harness author, not a human reviewer. The reviewer also reviewed Candidate 2 and knows the public protocol and fault receipt digests, but not the fault contents or witnesses.

## Independent checks

- Retrieved and SHA-256 checked every entry in the candidate manifest (48) and evidence seal (35): 83/83 matches. Candidate digest `2abf95a4a0913b8c1382e53419436dd0aea18c3362ef11fcbf4916157b386402`. The two sets cover different paths.
- `python3 -I harness-3/src/freeze.py check`: UNCHANGED.
- Five registered public host files retrieved as bytes only; all five file digests match. Required for the synthetic campaign's public-program construction, not compiled.
- `python3 -I harness-3/tests/negatives.py`: 66/66 passed in the independent host-only environment. This repeats the developer's tests, not an independent Docker run.
- Candidate 3 is an append-only change relative to the Candidate 2 review commit; the prior records remain.
- Docker/Podman were absent from the reviewer environment. The live sandbox probes, real controls, calibration and rehearsal were not independently replayed.

## Additional independent synthetic adversarial checks

All four produced `DECIDED` with an empty problem list, where a refusal or invalid/unresolved witness was required. These are tests of the acceptance rules using invented records, not evidence of corruption in the developer's runs or an exploit by any benchmark subject.

### R06 — Actual stored artifacts and harness copies are not rechecked

`Run.seal` records per-file digests in `artifacts` and `harness_src`. `validate_segment` checks the declared harness copy map against the candidate manifest but does not hash the copied files; it neither hashes nor validates the artifact map against actual files. Changing either file after the detection freeze, without changing any sealed JSON, leaves the final decision `DECIDED`. This violates Amendment-003's seal and freeze guarantees. The live witness path does separately check the R1 executable before use, which is useful but does not fix this final-decision gap.

Required: rehash actual sealed source and artifact files and check exact rosters, including missing/extra files; reconcile recorded executable digests with the sealed artifacts. Refuse if any change after seal/freeze. Cover both runs and the relevant witness artifacts.

### R07 — Witness sandbox identity not revalidated

`decide` checks only witness sandbox `all_passed`, not the pinned image, flags, exact nine-probe roster and results as it does in `validate_segment`. A witness record with `all_passed=true`, wrong image/flags and a failed probe is accepted. Required: reuse the same full sandbox verification in witness adjudication, bind the witness seal to approved files and actual harness/artifact files, and require its approval to be sealed. Add independent negative controls.

### R08 — Witness validity trusts the recorded difference flag

`classify_witness` checks freshness, count, normal exit, input and independent C value, but then trusts `z['differs']`. With `panic=false`, `rust_value=c_value`, and `differs=true`, an allegedly valid witness is accepted and final decision remains `DECIDED`. Required: rederive difference directly from checked numeric result or panic and reject inconsistent records; cross-check the frozen build/digest and witness bookkeeping at adjudication. Keep invalid vs unresolved distinct. Add negative controls for equal values, wrong flag, inconsistent panic/result, and non-fresh or incomplete records.

## Reproduction

Run from the experiment folder of the pinned checkout. This uses the existing synthetic `Camp` fixture, no Docker, no compiler, no real fault package. All records are in an ephemeral directory.

```sh
python3 -I - <<'PY'
import sys,tempfile,os,json
sys.path.insert(0,os.path.abspath('harness-3/tests'))
from negatives import *
with tempfile.TemporaryDirectory() as t:
 c=Camp(t); c.all()
 def report(label):
  x=c.decide(); print(label,x['status'],x['problems'][:2])
 report('baseline')
 d=seg_dir(c.d,1,'subjects')
 os.mkdir(d+'/harness-src')
 open(d+'/harness-src/x.py','w').write('x')
 os.mkdir(d+'/artifacts')
 open(d+'/artifacts/test.cell','wb').write(b'good')
 s=json.load(open(d+'/segment.json'))
 s['artifacts']['test.cell']=fsha(d+'/artifacts/test.cell')
 put(d+'/segment.json',s); c.freeze(); c.witness()
 report('sealed artifact and source present')
 open(d+'/artifacts/test.cell','wb').write(b'bad')
 report('sealed artifact changed after detection freeze')
 open(d+'/artifacts/test.cell','wb').write(b'good')
 open(d+'/harness-src/x.py','w').write('changed')
 report('sealed harness copy changed after detection freeze')
 open(d+'/harness-src/x.py','w').write('x')
 c.witness(lambda q:q['sb'].update(image='wrong-image',
   flags=['wrong'],probes={'S01':{'passed':False}}))
 report('witness wrong sandbox image/flags and failed probe')
 c.witness(lambda q:q['r']['witness'][0]['replay'].update(
   rust_value=q['r']['witness'][0]['replay']['c_value'],
   panic=False,differs=True))
 report('witness claims difference but equal values')
PY
```

Observed: all six printed lines had `DECIDED []` (including baseline and the initial sealed file setup). The four defect probes should not be accepted as a valid complete campaign.

## Next gate

Return Candidate 3 to the harness developer for additive amendment and a fresh sealed candidate. Preserve Candidate 3 and evidence, update negative tests and repeat disclosed controls only. No independent Docker replay of Candidate 3 is necessary for acceptance while these findings hold. Independent Docker replay remains required for the eventual corrected candidate before any release. It requires a Docker-capable machine with the pinned image, frozen input streams and controls; VPS use remains a separate owner decision.

Subject execution, code-package release and witness-package release remain closed. No H-A or H-B inference follows from this review.
