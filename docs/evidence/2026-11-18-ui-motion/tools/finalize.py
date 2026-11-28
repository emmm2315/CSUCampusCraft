from pathlib import Path
import json,hashlib,re,gzip
S=Path(__file__).resolve().parents[1];E=S/'delivery'
missing=[]
for label,url in re.findall(r'\[([^\]]+)\]\(([^)]+)\)',(E/'README.md').read_text(encoding='utf-8')):
 if '://' not in url and not (E/url.split('#')[0]).exists():missing.append(url)
assert not missing,missing
for p in (E/'attempt7/browser/media').glob('*.json'):
 data=json.loads(p.read_text(encoding='utf-8'));assert hashlib.sha256((p.parent/data['video']).read_bytes()).hexdigest()==data['videoSha256']
 for frame in data['keyFrames']:assert hashlib.sha256((p.parent/frame['path']).read_bytes()).hexdigest()==frame['sha256']
patterns={'bcrypt_value':rb'\$2[aby]\$\d\d\$[./0-9A-Za-z]{53}','raw_session_cookie':rb'CSUCAMPUSCRAFT_(?:USER|ADMIN)_SESSION=[A-Fa-f0-9]{24,64}'}
findings=[];count=0
for p in E.rglob('*'):
 if not p.is_file() or p.suffix.lower() in ('.png','.jpg','.webm'):continue
 raw=p.read_bytes()
 if p.suffix=='.gz':raw=gzip.decompress(raw)
 count+=1
 for name,pattern in patterns.items():
  if re.search(pattern,raw):findings.append({'file':p.relative_to(E).as_posix(),'type':name})
scan={'overall':'PASS' if not findings else 'FAIL','text_files_scanned':count,'gzip_decompressed':True,'findings':findings,'scope':'Supplemental archive rules; core verification-final-scan also used actual in-memory secrets before cleanup. New root material contains public metadata and hashes only.'}
(E/'archive-supplemental-scan.json').write_text(json.dumps(scan,indent=2),encoding='utf-8');assert not findings
files=[p for p in sorted(E.rglob('*')) if p.is_file() and p!=E/'artifacts.sha256']
(E/'artifacts.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(E).as_posix()+'\n' for p in files),encoding='utf-8',newline='\n')
print(json.dumps({'files':len(files)+1,'bytes':sum(p.stat().st_size for p in E.rglob('*') if p.is_file()),'links_missing':missing,'sensitive_findings':len(findings)},indent=2))

