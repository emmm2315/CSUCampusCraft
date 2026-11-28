from pathlib import Path
import hashlib,json,subprocess

stage=Path(__file__).resolve().parent.parent
repo=Path('D:/Github Projects/CSUCampusCraft')
tested='4ca022377b6a698b5fde66579b5792701fbce1b9'
sha=lambda b:hashlib.sha256(b).hexdigest()
bindings=[]
for module in ('csucampuscraft-user','csucampuscraft-admin'):
    for name in ('css/app.css','js/app.js','js/theme.js','js/motion.js'):
        rel=f'{module}/src/main/resources/static/{name}'
        candidate=(stage/'candidate'/rel).read_bytes()
        blob=subprocess.check_output(['git','show',f'{tested}:{rel}'],cwd=repo)
        assert candidate.replace(b'\r\n',b'\n')==blob.replace(b'\r\n',b'\n'),rel
        bindings.append({'path':rel,'physical_candidate_sha256':sha(candidate),'git_blob_sha256':sha(blob),'exact_bytes_equal':candidate==blob,'code_equal_after_explicit_CRLF_to_LF':True})
vm=json.loads((stage/'docs-work/audit-theme-vm.json').read_text(encoding='utf8'))
scope=json.loads((stage/'docs-work/audit-source-scope.json').read_text(encoding='utf8'))
assert len(vm['cases'])==9 and all(x['pass'] for x in vm['cases'])
assert len(scope['checks'])==9 and all(x['pass'] for x in scope['checks'])
assert vm['sources']['motion.js']==bindings[3]['physical_candidate_sha256']
assert vm['sources']['app.js']==bindings[1]['physical_candidate_sha256']
report={'tested_sha':tested,'source_assets':bindings,'independent_vm_cases':9,'independent_scope_checks':9,'boundary':'Real browser, HTTP/SQL, media, no-JS/reduce and cleanup are separate fresh verification results. Prefix comparisons explicitly normalize EOL; runtime asset hashes are physical candidate bytes.'}
(stage/'docs-work/audit-tested-bind.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'tested_sha':tested,'assets_code_bound':len(bindings),'vm_passed':9,'scope_passed':9,'raw_git_blob_differences':[x['path'] for x in bindings if not x['exact_bytes_equal']]},ensure_ascii=False))
