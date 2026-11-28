from pathlib import Path
import json,hashlib,shutil,gzip,subprocess
S=Path(__file__).resolve().parents[1];V=S/'verification';E=S/'delivery';R=Path('D:/Github Projects/CSUCampusCraft')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True)
 if src.is_dir():shutil.copytree(src,dst,dirs_exist_ok=True)
 else:shutil.copyfile(src,dst)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
assert not E.exists(),'delivery already exists; do not silently overwrite archived results'
finals=[p for p in (V/'evidence').glob('attempt*') if (p/'result.json').exists() and load(p/'result.json').get('phase')=='after' and load(p/'result.json').get('overall')=='PASS' and (p/'browser/result.json').exists() and load(p/'browser/result.json').get('overall')=='PASS'];assert finals,'No passing complete after attempt';final=max(finals,key=lambda p:int(p.name.replace('attempt','')));a4=load(final/'result.json');b4=load(final/'browser/result.json')
assert a4['overall']=='PASS' and b4['overall']=='PASS'
assert a4['tested_sha']=='4031e435460fa04fbcba3508be0406d697f9cd2f'
for p in sorted((V/'evidence').iterdir()):copy(p,E/p.name)
index=load(V/'delivery-index.json')
for entry in index['entries']:
 p=entry['path']
 if p!='evidence' and not p.startswith('evidence/') and (V/p).exists():copy(V/p,E/'diagnostics'/p)
for name in index.get('additionalGeneratedArtifacts',[]):copy(V/name,E/name)
for p in V.glob('cleanup*'):
 if p.is_file():copy(p,E/'cleanup'/p.name)
for p in ['delivery-index.json','tool-environment-notes.md']:
 if (V/p).exists():copy(V/p,E/p)
for p in ['selector-preservation.json','selectors-after.json','scope-preservation.json','jar-business-preservation.json','template-candidates.json']:
 copy(S/p,E/'contracts'/p)
for p in ['identity.json','selectors-main.json','selectors-static.json','jar-business-before.json']:
 copy(S/'baseline'/p,E/'contracts/baseline'/p)
raw=(S/'baseline/tracked-sha256.json').read_bytes();compressed=gzip.compress(raw,mtime=0)
(E/'contracts/baseline/tracked-sha256.json.gz').write_bytes(compressed)
(E/'contracts/baseline/compression.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'stored_sha256':hashlib.sha256(compressed).hexdigest(),'source_bytes':len(raw),'stored_bytes':len(compressed),'decompress_equal':gzip.decompress(compressed)==raw},indent=2),encoding='utf-8')
for p in (S/'docs-work').iterdir():
 if p.is_file() and 'draft' not in p.name and not p.name.startswith('motion-section') and p.name!='build_doc_candidates.py':copy(p,E/'source-review'/p.name)
for p in ['manifest.json','static-audit.json','theme-vm-result.json','final-review.md']:
 if (S/'motion-runtime'/p).exists():copy(S/'motion-runtime'/p,E/'source-review/initial-candidate'/p)
copy(S/'motion-runtime/patch-reduce',E/'source-review/reduce-patch')
copy(S/'tools',E/'tools')
(E/'.gitattributes').write_bytes(b'* -text\n')
changed=subprocess.check_output(['git','-c','core.quotepath=false','diff','--name-only','db87f1e..HEAD'],cwd=R)
(E/'ui-code-files.txt').write_bytes(changed)
summary={'tested_ui_sha':a4['tested_sha'],'static_baseline_sha':'db87f1edb56962867868a72f650dcd4f7c6c2fa5','main_unchanged_sha':'e2bdeb9df9cc7888383ef7afa28d5fbe94f29696','final_attempt':final.name,'harness_checks':a4['checks'],'harness_failed':a4['checks_failed'],'browser_checks':len(b4['checks']),'browser_failed':sum(not x['passed'] for x in b4['checks']),'clips':len(b4['clips']),'webm_bytes':sum(x['bytes'] for x in b4['clips']),'layout_samples':len(b4['layouts']),'max_recorded_cls':max(x.get('cls',0) for x in b4['layouts']),'jars':{'user':a4['user_jar_sha256'],'admin':a4['admin_jar_sha256']},'private_mysql_port':a4['mysql_port'],'private_mysql_uuid':a4['mysql_uuid'],'scope':'UI-only bounded regression, not a rerun claim for all frozen STEP13 P0','failures_preserved':['attempt2: exact modulo tool floating-point error','reduce-press-probe-attempt2: real legacy reduce active1px failure, fixed4031','attempt3: tool sampled busy after303; originalFAIL retained','attempt4: unhandled navigation rejection in browser tool; original stderr retained','attempt5: navigation context tool read failed before full suite','attempt6: timed navigation barrier old-world read, tool failure only'],'historical_evidence_unchanged':load(S/'scope-preservation.json')['old_evidence_files_byte_identical']}
(E/'result.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False))



