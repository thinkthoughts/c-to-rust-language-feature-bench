"""Bookkeeping on finished work. Starts no container.
 report.py k10 CAMPAIGN STAGE              the two runs of a segment must have identical canonical records
 report.py check CAMPAIGN RUN STAGE [CODE_PACKAGE]
 report.py time CAMPAIGN
 report.py project CALIBRATION_RUN         resource projection from K01 only
 report.py decide CAMPAIGN CODE_PACKAGE WITNESS_PACKAGE STREAMS     H-A and H-B by the registered rules, or a refusal"""
import json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from core import *
def k10(c,stage):
    d=[fsha(os.path.join(seg_dir(c,k,stage),'canonical.json')) for k in(1,2)]; return dict(control='K10',stage=stage,identical=d[0]==d[1],sha256=d,ok=d[0]==d[1])
def check(c,k,stage,pk=None):
    q=load_faults(pk,RECEIPT[0]) if pk else None; p,r=validate_segment(c,int(k),stage,verify_candidate(),q,RECEIPT[0]); return dict(ok=not p,problems=p,controls=check_controls(r) if r and stage=='controls' else None,ledger=ledger(r) if r else None)
def time_(c): u,p=check_time(c); return dict(ok=not p,seconds=u,problems=p,limits=dict(run=LIMITS['run'],both=LIMITS['both']))
def project(d):
    c=json.load(open(d+'/results.json'))['cells']; t={}; run=lambda x: next(s for s in x['steps'] if s['kind']=='run-rust')
    for x in c:
        assert x['completeness']=='COMPLETE' and x['stage']=='K01'
        t[x['function'],x['profile']]=dict(seconds=run(x)['wall'],overhead=x['wall']-run(x)['wall'],rate=x['actual']/run(x)['wall'],peak_kib=max(s['peak_kib'] for s in x['steps']))
    slow={n:max(t[n,p]['seconds'] for p in('R1','R2')) for n in F}; over=max(v['overhead'] for v in t.values()); T=sum(slow.values()); b={n:SUBJ[n]['distinct_bodies'] for n in F}
    st=dict(controls=5*T+30*over+4*T+24*over+2*(slow['f1']+slow['choose']+2*slow['hmix'])+2*60+10*over+7*slow['cb0']+7*over+60,subjects=2*sum(b[n]*slow[n] for n in F)+52*over,blinded=10*T+60*over); tot=sum(st.values())
    return dict(basis='K01 cells only, each stage at the slower profile and at full count',per_cell={f'{n}/{p}':{k:round(v,3) if k!='rate' else round(v) for k,v in q.items()} for (n,p),q in t.items()},segment_seconds={k:round(v) for k,v in st.items()},excluded='public runner, sandbox verification, reference builds, fingerprint checks',
      one_run_hours=round(tot/3600,3),both_runs_hours=round(2*tot/3600,3),slowest_cell_seconds=round(max(slow.values())+over,1),limits=dict(run_hours=12,both_runs_hours=24,cell_minutes=60),ok=tot<43200 and 2*tot<86400,not_covered='speed of unseen blinded faults and panicking bodies; the registered limits stop them')
def decide_(c,pk,wp,st):
    c=os.path.abspath(c); cand=verify_candidate(); d=c+'/witness/'
    if not os.path.exists(d+'segment.json'): raise Refused('the witness step has not been done')
    require('witness',[json.load(open(d+a)) for a in json.load(open(d+'segment.json'))['approvals']],cand,fsha(c+'/DETECTION-FREEZE.json'))      # before the package is opened again
    q=load_faults(pk,RECEIPT[0]); r=decide(c,cand,q,RECEIPT[0],open_witness_package(wp,RECEIPT[2],[x['id'] for x in q]),RECEIPT[2],stream_position(st)); return dict(r,ok=r['status']=='DECIDED')
if __name__=='__main__':
    try: r=dict(k10=k10,check=check,time=time_,project=project,decide=decide_)[sys.argv[1]](*sys.argv[2:])
    except Refused as e: raise SystemExit('REFUSED: '+str(e))
    print(json.dumps(r,indent=1)); sys.exit(not r['ok'])
