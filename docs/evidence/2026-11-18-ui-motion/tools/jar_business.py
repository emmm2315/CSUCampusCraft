from pathlib import Path
import hashlib,json,sys,zipfile
ROOT=Path('D:/Github Projects/CSUCampusCraft');STAGE=Path(__file__).resolve().parent.parent
def extract():
    out={}
    for app in ('user','admin'):
        p=ROOT/f'csucampuscraft-{app}/target/csucampuscraft-{app}-0.0.1-SNAPSHOT.jar'
        with zipfile.ZipFile(p) as z:out[app]={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.endswith('.class') or n.startswith('BOOT-INF/lib/') and not n.endswith('/')}
    return out
data=extract();p=STAGE/'baseline/jar-business-before.json'
if sys.argv[1]=='before':
    assert not p.exists();p.write_text(json.dumps(data,indent=2),encoding='utf-8');print({k:len(v) for k,v in data.items()})
else:
    old=json.loads(p.read_text(encoding='utf-8'));report={'overall':'PASS' if old==data else 'FAIL','apps':{k:{'original_entries':len(old[k]),'current_entries':len(data[k]),'changed':[n for n,h in old[k].items() if data[k].get(n)!=h],'added':sorted(set(data[k])-set(old[k]))} for k in old}}
    (STAGE/'jar-business-preservation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report));assert old==data
