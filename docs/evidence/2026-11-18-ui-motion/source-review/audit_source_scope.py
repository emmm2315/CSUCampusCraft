from pathlib import Path
import hashlib,json,re,subprocess

stage=Path(__file__).resolve().parent.parent
repo=Path('D:/Github Projects/CSUCampusCraft')
candidate=stage/'candidate'
baseline='db87f1edb56962867868a72f650dcd4f7c6c2fa5'
sha=lambda b:hashlib.sha256(b).hexdigest()
checks=[]
sources={}
for module in ('csucampuscraft-user','csucampuscraft-admin'):
    base=Path(module)/'src/main/resources/static'
    originals={p:subprocess.check_output(['git','show',f'{baseline}:{(base/p).as_posix()}'],cwd=repo) for p in ('js/app.js','js/theme.js','css/app.css')}
    replacements={p:(candidate/base/p).read_bytes() for p in ('js/app.js','js/theme.js','css/app.css','js/motion.js')}
    # Git LF and preserved Windows CRLF may coexist in the same candidate.
    # Compare code after explicit EOL normalization; hash physical files separately.
    originals={p:b.replace(b'\r\n',b'\n') for p,b in originals.items()}
    normalized={p:b.replace(b'\r\n',b'\n') for p,b in replacements.items()}
    marker=b'/* Pure presentation enhancement.'
    assert originals['js/app.js'].count(marker)==1
    business=originals['js/app.js'].split(marker)[0]
    assert normalized['js/app.js'].startswith(business)
    assert normalized['js/theme.js'].startswith(originals['js/theme.js'])
    assert normalized['css/app.css'].startswith(originals['css/app.css'])
    checks.extend([
      {'module':module,'check':'original-business-form-and-image-IIFE-code-prefix-after-EOL-normalization','pass':True,'normalized_bytes':len(business)},
      {'module':module,'check':'original-sync-theme-bootstrap-code-prefix-after-EOL-normalization','pass':True,'normalized_bytes':len(originals['js/theme.js'])},
      {'module':module,'check':'original-static-styles-code-prefix-after-EOL-normalization','pass':True,'normalized_bytes':len(originals['css/app.css'])}])
    motion=replacements['js/motion.js'].decode('utf8')
    for forbidden in (r'\bfetch\s*\(',r'\bXMLHttpRequest\b',r'\bnavigator\.sendBeacon\b',r'\bFormData\b',r'\brequestSubmit\s*\('):
        assert not re.search(forbidden,motion),forbidden
    checks.append({'module':module,'check':'motion-no-network-or-form-submit-primitives','pass':True,'scope':'literal source scan, not dynamic proof'})
    sources[module]={p:{'bytes':len(b),'sha256':sha(b)} for p,b in replacements.items()}
assert sources['csucampuscraft-user']==sources['csucampuscraft-admin'],'Both apps must package byte-identical common runtime assets'
checks.append({'check':'both-apps-css-and-three-JS-byte-identical','pass':True})
report={'kind':'independent-source-audit','baseline_sha':baseline,'baseline_checkout_eol':'Normalize CRLF to LF for both immutable baseline and candidate prefix comparison; physical candidate hashes are unmodified file bytes.','scope':'Code preservation against immutable UI-static baseline after explicit EOL normalization and bounded source scan. Runtime UX, accessibility, HTTP, SQL and final Git status require separate real-browser evidence.','checks':checks,'sources':sources}
(stage/'docs-work/audit-source-scope.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'checks_passed':len(checks),'sources':sources},ensure_ascii=False))
