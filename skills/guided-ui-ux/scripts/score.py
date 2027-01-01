#!/usr/bin/env python3
"""Grade preregistered checks and expose lost coverage. See references/audit-log.md."""
import argparse,csv,json,sys
from fractions import Fraction
POINTS = {"interaction":25, "feedback":25, "accessibility":20, "visual":20, "runtime":10}
OBSERVED={'pass','fail'}

def grade(rows):
    by={a:[r['status'] for r in rows if r['area']==a and r['status']!='na'] for a in POINTS}
    sizes={a:len(v) for a,v in by.items() if v}
    total=sum(POINTS[a] for a in sizes)
    result=dict(eligible=sum(sizes.values()),unverified=sum(r["status"]=="unverified" for r in rows),areas=sizes,omitted=[a for a in POINTS if not by[a]],
                coverage=None,grade=None,range=None,blockers=[r['id'] for r in rows if r.get('blocker')=='yes' and r['status'] in {'fail','unverified'}])
    if not total:return result
    def weight(s):
        return sum(Fraction(100*POINTS[a]*by[a].count(s),total*n) for a,n in sizes.items())
    p,f=weight('pass'),weight('fail')
    display=lambda v:round(float(v),2)
    result.update(coverage=display(p+f),grade=display(100*p/(p+f)) if p+f else None,range=[display(p),display(100-f)])
    return result

def report(reader,strict=False):
    phases='phase' in (reader.fieldnames or [])
    groups={}
    for n,raw in enumerate(reader,2):
        if None in raw or any(v is None for v in raw.values()):raise ValueError(f'row {n}: invalid column count')
        r={k:v.strip() for k,v in raw.items()}
        phase=r.get('phase','audit').lower()
        if phases and phase not in ('before','after'):raise ValueError(f'row {n}: invalid phase')
        g=groups.setdefault(phase,{})
        key=r.get('id','')
        if not key or key in g:raise ValueError(f'row {n}: missing or duplicate ID {key!r} in {phase}')
        for k in ('status','area','blocker'): r[k]=r.get(k,'').lower()
        if r['area'] not in POINTS or r['status'] not in OBSERVED|{'na','unverified'} or r['blocker'] not in ('','yes','no'):
            raise ValueError(f'row {n}: invalid area, status or blocker')
        if strict and (not r.get('evidence') or not r.get('scope') or not r.get('blocker')):
            raise ValueError(f'row {n}: include scope, evidence or reason, and blocker yes/no')
        g[key]=r
    if not groups:raise ValueError('no checks supplied')
    out={k:grade(list(g.values())) for k,g in groups.items()}
    if not phases:return out
    if set(groups)!={'before','after'}:raise ValueError('provide both phases or omit phase for a single audit')
    b,a=groups['before'],groups['after']
    common=sorted(a.keys()&b.keys())
    changed=[i for i in common if any(b[i].get(k)!=a[i].get(k) for k in ['area','scope','blocker']) or (a[i]['status']=='na') != (b[i]['status']=='na')]
    paired=[i for i in common if i not in changed and b[i]['status'] in OBSERVED and a[i]['status'] in OBSERVED]
    out['diff']=dict(paired=len(paired),changed_definition=changed,missing=sorted(b.keys()-a.keys()),added=sorted(a.keys()-b.keys()),
        lost_coverage=[i for i in common if b[i]['status'] in OBSERVED and a[i]['status'] not in OBSERVED],
        newly_measured=[i for i in common if a[i]['status'] in OBSERVED and b[i]['status'] not in OBSERVED],
        regressions=[i for i in paired if b[i]['status']=='pass' and a[i]['status']=='fail'],
        recovered=[i for i in paired if b[i]['status']=='fail' and a[i]['status']=='pass'],
        still_failing=[i for i in paired if b[i]['status']==a[i]['status']=='fail'])
    if paired:
        selected=set(paired)
        # Mask missing checks to retain the exact baseline weight per check.
        for p,g in groups.items():
            out['paired_'+p]=grade([g[i] if i in selected else dict(r,status='unverified')
                for i,r in b.items() if r['status']!='na'])
    return out

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv");ap.add_argument("--strict",action="store_true")
    ap.add_argument("--json",action="store_true");ap.add_argument("--gate",action="store_true")
    ap.add_argument("--require-complete",action="store_true",help="also reject unverified final checks in the declared scope")
    a=ap.parse_args()
    if a.require_complete:a.gate=True
    try:
        with open(a.csv,encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            if len(set(reader.fieldnames or []))!=len(reader.fieldnames or []):raise ValueError('duplicate columns')
            result=report(reader,a.strict or a.gate)
    except (OSError,ValueError,csv.Error) as e:ap.error(str(e))
    if a.json:print(json.dumps(result,indent=2,ensure_ascii=False))
    else:
        for phase,r in result.items():
            if phase=='diff':print('Pairing:',json.dumps(r,ensure_ascii=False));continue
            detail=f"verified grade {r['grade']}/100" if r['grade'] is not None else "insufficient evidence"
            print(f"{phase}: {detail} | coverage {r['coverage']}% | range {r['range']} | omitted {r['omitted']} | open or unverified blockers {r['blockers']}")
    if a.gate:
        d=result.get('diff',{})
        last=result.get('after',result.get('audit'))
        if a.require_complete and last['unverified']:return 1
        if last['grade'] is None or last['blockers'] or (d and (not d['paired'] or any(d[k] for k in ('regressions','lost_coverage','missing','changed_definition')))):return 1
    return 0
if __name__=='__main__':sys.exit(main())
