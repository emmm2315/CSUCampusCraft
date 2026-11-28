"""Fresh D4 C or D verification. No archived observations are loaded."""
from pathlib import Path
import json
import sys
import traceback
from harness import Harness
import concurrency_faults as cd

HERE=Path(__file__).resolve().parent
REPO=Path('D:/Github Projects/CSUCampusCraft')
SHA='9344c9f3b4195846ab0f0b05410b3901b13cee65'

def main():
    group,attempt=sys.argv[1:]
    if group not in ('C','D'):
        raise ValueError('Expected D4 subset C or D')
    if group=='C':
        ports=(18080,18081)
    else:
        ports=(Harness.freeport(),Harness.freeport())
        while ports[0]==ports[1]:
            ports=(ports[0],Harness.freeport())
    h=Harness(HERE/group,REPO,SHA,attempt,*ports)
    mapping=cd.C_MAP if group=='C' else cd.D_MAP
    groups={}
    for segment,case in mapping.items():
        groups.setdefault(case,[]).append(segment)
    h.plan=dict(h.plan)
    h.plan['scope']='D4 fresh P0 concurrency/fault segments only'
    h.plan['cases']=[dict(row,required_segments=groups[row['id']]) for row in h.plan['cases'] if row['id'] in groups]
    h.result['group']=group
    error=None
    try:
        for name in ['harness.py','concurrency_faults.py','ConcurrentHttpRunner.java','run_d4.py']:
            h.save('tools/'+name,(HERE/name).read_bytes())
        h.save('p0-plan-at-use.json',json.dumps(h.plan,ensure_ascii=False,indent=2))
        h.initialize()
        h.create_schema('csucampuscraft','demo')
        original=h.snapshot()
        counts=[original[table]['rows'] for table in cd.TABLES]
        h.check('fresh SQL02 demo 10 table seed counts',counts==[4,15,60,100,10,10,20,4,5,4],{'order':cd.TABLES,'counts':counts})
        h.check('42 enforced CHECK definitions',h.rows("SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE() AND CONSTRAINT_TYPE='CHECK' AND ENFORCED='YES';")=='42')
        h.save('demo-original.json',json.dumps(original,indent=2))
        results=cd.run_concurrency(h) if group=='C' else cd.run_faults(h)
        h.check('all fresh scenarios in selected D4 group passed',all(row['result']=='PASS' for row in h.matrix()))
        h.save('group-result.json',json.dumps(results,ensure_ascii=False,indent=2))
    except BaseException as failed:
        error=failed
        h.save('failure.txt',traceback.format_exc())
        print(type(failed).__name__+': '+str(failed),flush=True)
    finally:
        result=h.finish(error)
        print('D4_'+group+'_RESULT '+str(h.evidence / 'result.json')+' '+result['overall'],flush=True)
    return int(result['overall']!='PASS')

if __name__=='__main__':
    raise SystemExit(main())

