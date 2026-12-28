"""Pure bookkeeping on finished runs. usage:
 report.py k10 RUN1 RUN2             canonical results of two clean runs must be identical
 report.py ledger RUN                compare a controls run with amendments/002/accounting.json
 report.py project CALIBRATION_RUN   resource projection from K01 only
 report.py decide CONTROLS SUBJECTS BLINDED BLINDED_PUBLIC WITNESS   H-A and H-B by the registered rules"""
import json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from core import *
J=lambda d,f: json.load(open(os.path.join(d,f)))
def k10(a,b):
    x,y=J(a,'canonical.json'),J(b,'canonical.json'); d=[k for k in x if x[k]!=y.get(k)]
    return dict(control='K10',identical=x==y,differing_sections=d,sha256=[fsha(a+'/canonical.json'),fsha(b+'/canonical.json')])
def ledger(d):
    l=J(d,'results.json')['ledger']; want={r['cells_stage']:r for r in ACC['one_run'] if r.get('open_stage')}; o={}
    for k,r in want.items():
        g=l.get(k,dict(cells=0,planned=0,actual=0,replays=0)); ex=r['comparisons_are']=='exact'
        o[k]=dict(cells=[r['cells'],g['cells']],planned=[r['comparisons'],g['planned']],actual=g['actual'],replays=[r['single_input_replays_max'],g['replays']],shortfalls=g.get('shortfalls',[]),
          ok=r['cells']==g['cells'] and r['comparisons']==g['planned'] and g['replays']<=r['single_input_replays_max'] and (g['actual']==g['planned'] if ex else g['actual']<=g['planned']))
    return dict(stages=o,extra_stages=sorted(set(l)-set(want)),all_ok=all(v['ok'] for v in o.values()) and set(l)==set(want))
def project(d):
    c=J(d,'results.json')['cells']; t={}; run=lambda x: next(s for s in x['steps'] if s['kind']=='run-rust')
    for x in c:
        assert x['completeness']=='COMPLETE' and x['stage']=='K01'
        t[x['function'],x['profile']]=dict(seconds=run(x)['wall'],overhead=x['wall']-run(x)['wall'],rate=x['actual']/run(x)['wall'],peak_kib=max(s['peak_kib'] for s in x['steps']))
    slow={n:max(t[n,p]['seconds'] for p in('R1','R2')) for n in F}; over=max(v['overhead'] for v in t.values()); b={n:SUBJ[n]['distinct_bodies'] for n in F}
    st=dict(oracle=5*sum(slow.values())+30*over,K01=2*sum(slow.values())+12*over,disclosed_faults=2*sum(slow.values())+12*over,special=2*(slow['f1']+slow['choose']+2*slow['hmix'])+2*60+10*over+2*slow['cb0'],subjects=2*sum(b[n]*slow[n] for n in F)+52*over,blinded=2*5*sum(slow.values())+60*over)
    tot=sum(st.values()); cell=max(slow.values())+over
    return dict(basis='K01 cells only; every stage is priced at the slower of R1 and R2 and at full count, so early stops at the divergence cap would only shorten it',
      per_cell={f'{n}/{p}':{k:round(v,3) if k!='rate' else round(v) for k,v in q.items()} for (n,p),q in t.items()},container_overhead_seconds_max=round(over,2),stage_seconds={k:round(v) for k,v in st.items()},
      excluded='public-runner stages (K09, 36 faults), sandbox verification, reference build',one_run_hours=round(tot/3600,3),both_runs_hours=round(2*tot/3600,3),slowest_cell_seconds=round(cell,1),
      limits=dict(run_hours=12,both_runs_hours=24,cell_minutes=60),fits=tot<43200 and 2*tot<86400 and cell<3600,share_of_run_limit=round(tot/43200,4),not_covered='speed of unseen blinded faults and panicking bodies; the registered limits stop them')
def public_detects(o):
    q=next(iter((o.get('results') or {}).values()),None)
    return None if not q or q['source_exit'] is None or not q['target_compiled'] else not q['accepted']
def decide(controls,subj,blind,pub,wit):
    ok=J(controls,'results.json')['checks'].get('all') is True; r1=lambda d,s: [c for c in J(d,'results.json')['cells'] if c['stage']==s and c['profile']=='R1']
    a=r1(subj,'subjects'); w={x['id']:x for x in J(wit,'results.json')['checks']['witness']}; p={o['name'].split()[-1]:public_detects(o) for o in J(pub,'results.json')['public']}
    seen=lambda c: True if c['verdict']=='DIVERGES' else False if c['verdict'].startswith('AGREES') else None
    rows=[dict(id=c['cell'],function=c['function'],valid=w[c['cell']]['valid'],open_input=seen(c),public=p.get(c['cell']),witness_in_stream=w[c['cell']]['in_stream']) for c in r1(blind,'blinded')]
    return dict(controls_ok=ok,H_A=decide_HA(a,ok),bodies_diverging_R1=sum(c['verdict']=='DIVERGES' for c in a),H_B=decide_HB(rows,ok),by_witness_position={str(k):dict(valid=sum(r['valid'] and r['witness_in_stream'] is k for r in rows),open_input=sum(r['valid'] and r['witness_in_stream'] is k and r['open_input'] is True for r in rows)) for k in(True,False)},rows=rows)
if __name__=='__main__': r=dict(decide=decide,k10=k10,ledger=ledger,project=project)[sys.argv[1]](*sys.argv[2:]); print(json.dumps(r,indent=1)); sys.exit(0 if 'H_A' in r else r.get('identical',r.get('all_ok',r.get('fits'))) is not True)
