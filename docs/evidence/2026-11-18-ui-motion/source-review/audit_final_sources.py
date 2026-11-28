from pathlib import Path
import hashlib,json,re,subprocess

stage=Path(__file__).resolve().parent.parent
repo=Path('D:/Github Projects/CSUCampusCraft')
tested='4031e435460fa04fbcba3508be0406d697f9cd2f'
baseline='db87f1edb56962867868a72f650dcd4f7c6c2fa5'
sha=lambda b:hashlib.sha256(b).hexdigest()
norm=lambda b:b.replace(b'\r\n',b'\n')
checks=[];bindings=[];asset_groups={}
for module in ('csucampuscraft-user','csucampuscraft-admin'):
    assets={}
    for filename in ('css/app.css','js/app.js','js/theme.js','js/motion.js'):
        rel=f'{module}/src/main/resources/static/{filename}'
        physical=(repo/rel).read_bytes()
        blob=subprocess.check_output(['git','show',f'{tested}:{rel}'],cwd=repo)
        assert norm(physical)==norm(blob),rel
        assets[filename]=physical
        bindings.append({'path':rel,'physical_build_input_sha256':sha(physical),'git_blob_sha256':sha(blob),'exact_bytes_equal':physical==blob,'code_equal_after_explicit_CRLF_to_LF':True})
    original={p:subprocess.check_output(['git','show',f'{baseline}:{module}/src/main/resources/static/{p}'],cwd=repo) for p in ('css/app.css','js/app.js','js/theme.js')}
    old_business=norm(original['js/app.js']).split(b'/* Pure presentation enhancement.')[0]
    assert norm(assets['js/app.js']).startswith(old_business)
    assert norm(assets['js/theme.js']).startswith(norm(original['js/theme.js']))
    assert norm(assets['css/app.css']).startswith(norm(original['css/app.css']))
    checks.extend([{'module':module,'check':s,'pass':True} for s in ('original-form-image-IIFE-after-EOL-normalization','original-theme-bootstrap-after-EOL-normalization','original-static-CSS-after-EOL-normalization')])
    motion=assets['js/motion.js'].decode('utf8')
    for forbidden in (r'\bfetch\s*\(',r'\bXMLHttpRequest\b',r'\bnavigator\.sendBeacon\b',r'\bFormData\b',r'\brequestSubmit\s*\('):
        assert not re.search(forbidden,motion),forbidden
    checks.append({'module':module,'check':'bounded-no-network-or-form-submit-primitive-scan','pass':True})
    css=assets['css/app.css'].decode('utf8')
    assert ':is(button, .button, input[type="submit"], .ef-btn, summary.button):active { transform: none !important; }' in css
    asset_groups[module]={p:sha(b) for p,b in assets.items()}
assert asset_groups['csucampuscraft-user']==asset_groups['csucampuscraft-admin']
checks.append({'check':'both-apps-four-physical-assets-identical','pass':True})
vm=json.loads((stage/'docs-work/audit-theme-vm-final.json').read_text(encoding='utf8'))
assert len(vm['cases'])==9 and all(r['pass'] for r in vm['cases'])
assert vm['sources']['motion.js']==asset_groups['csucampuscraft-user']['js/motion.js']
assert vm['sources']['app.js']==asset_groups['csucampuscraft-user']['js/app.js']
report={'tested_sha':tested,'baseline_sha':baseline,'source':'Actual repository physical build inputs, read-only; old staged candidates are preserved.','scope':'9 code/EOL-prefix and bounded-scan checks plus 9 deterministic actual-source theme VM cases; not a browser/business acceptance result.','checks':checks,'vm_cases_passed':9,'bindings':bindings,'physical_assets':asset_groups,'follow_up':'Two CSS-only reduced-motion :active transform:none overrides added after 4ca0223. Existing 4ca0223 memo and source/VM reports are retained.'}
(stage/'docs-work/audit-final-bind.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'tested_sha':tested,'scope_checks_passed':len(checks),'vm_passed':9,'physical_assets':asset_groups,'git_blob_EOL_only_differences':[b['path'] for b in bindings if not b['exact_bytes_equal']]},ensure_ascii=False))
