from pathlib import Path
import json,hashlib,subprocess
R=Path('D:/Github Projects/CSUCampusCraft');S=Path(__file__).resolve().parents[1]
base=json.loads((S/'baseline/tracked-sha256.json').read_text(encoding='utf-8'))
allowed={p.relative_to(S/'candidate').as_posix() for p in (S/'candidate').rglob('*') if p.is_file()}
allowed|={'README.md','docs/UI设计规范.md'}
changed=[];unexpected=[];prior_evidence=0
for p,h in base.items():
 now=hashlib.sha256((R/p).read_bytes()).hexdigest()
 if p.startswith('docs/evidence/'):prior_evidence+=1
 if now!=h:
  changed.append(p)
  if p not in allowed:unexpected.append(p)
identity=json.loads((S/'baseline/identity.json').read_text(encoding='utf-8'))
excluded=identity['excluded_untracked'];docsha=hashlib.sha256((R/excluded).read_bytes()).hexdigest()
result={'overall':'PASS' if not unexpected and docsha==identity['excluded_sha256'] else 'FAIL','tracked_baseline_files':len(base),'old_evidence_files_byte_identical':prior_evidence,'permitted_changed_files':changed,'unexpected_changes':unexpected,'excluded_untracked':excluded,'excluded_sha256_before':identity['excluded_sha256'],'excluded_sha256_after':docsha,'excluded_unchanged':docsha==identity['excluded_sha256'],'main_sha':subprocess.check_output(['git','rev-parse','main'],cwd=R,text=True).strip(),'branch':subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip(),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()}
(S/'scope-preservation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='permitted_changed_files'},ensure_ascii=False))
assert result['overall']=='PASS'
assert result['main_sha']=='e2bdeb9df9cc7888383ef7afa28d5fbe94f29696'
