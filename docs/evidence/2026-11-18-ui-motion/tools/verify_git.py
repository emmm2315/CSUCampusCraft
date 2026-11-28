from pathlib import Path
import subprocess,hashlib,json,sys
R=Path('D:/Github Projects/CSUCampusCraft');S=Path(__file__).resolve().parents[1];prefix='docs/evidence/2026-11-18-ui-motion/';E=R/prefix
raw=subprocess.check_output(['git','ls-files','--stage','-z','--',prefix],cwd=R)
rows=[];differences=[]
for record in raw.split(b'\0'):
 if not record:continue
 metadata,path=record.split(b'\t',1);path=path.decode('utf-8');expected=metadata.split()[1].decode();body=(R/path).read_bytes();actual=hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest();rows.append((path,actual))
 if actual!=expected:differences.append(path)
assert not differences,differences
if sys.argv[1]=='pre':
 report={'status':'PASS','tested_ui_sha':'4031e435460fa04fbcba3508be0406d697f9cd2f','scope':'All currently staged evidence input files except this newly generated report and the regenerated root artifacts.sha256; the final assembly is separately rechecked after both are staged.','checked_input_files':sum(not p.endswith('/artifacts.sha256') or p!=prefix+'artifacts.sha256' for p,h in rows),'differences':[],'byte_policy':'New folder * -text; raw Git blob SHA-1 compared with literal stored bytes.'}
 (E/'git-byte-preservation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 files=[p for p in sorted(E.rglob('*')) if p.is_file() and p!=E/'artifacts.sha256']
 (E/'artifacts.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(E).as_posix()+'\n' for p in files),encoding='utf-8',newline='\n')
else:
 for line in (E/'artifacts.sha256').read_text(encoding='utf-8').splitlines():
  h,p=line.split('  ',1);assert hashlib.sha256((E/p).read_bytes()).hexdigest()==h,p
 report={'overall':'PASS','staged_evidence_files':len(rows),'all_staged_blobs_equal_raw_files':True,'artifacts_sha256_verified':True,'bytes':sum(p.stat().st_size for p in E.rglob('*') if p.is_file())}
 (S/'final-git-byte-check.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
