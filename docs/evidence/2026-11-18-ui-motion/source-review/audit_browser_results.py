from pathlib import Path
import hashlib,json

stage=Path(__file__).resolve().parent.parent
source=stage/'verification/evidence/attempt7/browser/result.json'
raw=source.read_bytes();x=json.loads(raw.decode('utf8'))
assert x['overall']=='PASS' and len(x['checks'])==129 and all(r['passed'] for r in x['checks'])
layouts=x['layouts'];assert len(layouts)==87
assert len([r for r in layouts if not r['id'].startswith('ERROR-')])==57
assert len([r for r in layouts if r['id'].startswith('ERROR-')])==30
assert all(r['documentWidth']<=r['viewport'] for r in layouts)
assert len(x['emptyStates'])==4
assert x['parallax']['desktop']['scrollWidth']==x['parallax']['desktop']['innerWidth']==1366
assert not x['parallax']['reset']['x'] and not x['parallax']['reset']['y']
assert not x['parallax']['touch']['fine'] and not x['parallax']['touch']['x'] and not x['parallax']['touch']['y']
assert x['reducedPress']['pressed']=={'active':True,'transform':'none','animations':0}
assert x['noJs']['contentVisible'] and x['noJs']['documentWidth']==390 and not x['noJs']['themeControlVisible']
cls=sorted(set(r.get('cls',0) for r in layouts))
report={'kind':'independent-read-only-browser-result-consistency-review','tested_sha_declared_by_parent_run':'4031e435460fa04fbcba3508be0406d697f9cd2f','source':'verification/evidence/attempt7/browser/result.json','source_sha256':hashlib.sha256(raw).hexdigest(),'scope':'Independently read and cross-checked recorded observations; did not rerun or replace browser automation, HTTP/SQL or cleanup. Source SHA/environment binding remains in the parent attempt manifest.','observed':{'overall':x['overall'],'checks':129,'failed_checks':0,'layout_records':87,'business_layout_records':57,'error_layout_records':30,'viewport_widths':sorted(set(r['viewport'] for r in layouts)),'maximum_document_overflow_px':max(r['documentWidth']-r['viewport'] for r in layouts),'empty_states':4,'cls_observed_values':cls,'parallax':x['parallax'],'reduced_press':x['reducedPress'],'no_js':x['noJs'],'missing_loader':x['resourceFailure'],'external_requests':x['externalRequests']},'limits':['Observed CLS is small but not uniformly zero; no all-browser/device promise.','Layout viewport field is a width integer; fixed heights come from the captured tool/context configuration.','These recorded page/viewport checks do not establish every possible state, real device, full WCAG or historical all-P0 regression.','The initial independent summary helper mistook viewport as an object and raised TypeError; corrected int reading only, with no source/result mutation or product failure.']}
(stage/'docs-work/audit-browser-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'source_sha256':report['source_sha256'],'observed_checks':129,'layouts':87,'max_cls':max(cls)},ensure_ascii=False))
