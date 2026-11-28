from pathlib import Path
import hashlib,json

stage=Path(__file__).resolve().parent.parent
p=stage/'verification/motion_browser.cjs'
b=p.read_bytes();marker=b'// Dynamic and initial reduced-motion must remove CSS/WAAPI/ViewTransition work.'
assert b.count(marker)==1
tail=b[b.index(marker):]
report={
 'kind':'read-only-verification-tool-review',
 'product_tested_sha':'4031e435460fa04fbcba3508be0406d697f9cd2f',
 'tool':'verification/motion_browser.cjs',
 'tool_file_sha256_at_memo_generation':hashlib.sha256(b).hexdigest(),
 'reviewed_tail_sha256':hashlib.sha256(tail).hexdigest(),
 'scope':'Reviewed reduced-motion, missing-loader, layout/empty-state loops, plus nativeNoJs flow. Source review only; execution results remain the verification agent outputs. Tool and product were not edited by this reviewer.',
 'observations':[
  'No mandatory selector/timing blocker found in the reviewed tail.',
  'Four empty-state markers and three native disclosure markers were matched against actual templates using rg.',
  'No-JS login fills the password last (retaining focus), then Enter; quantity submit explicitly focuses the native submit button before Enter. The real 303 assertions must still run.',
  'Reduce probe presses with real mouse down, reads active transform, moves away before releasing to avoid a search submission.',
  'Missing motion.js route is registered after the general route and specifically aborts the local enhancement resource.',
  'Initial reduce check itself proves no active animations and absence of ef-motion class; complete content visibility needs the later real page layout/heading checks.',
  'CLS is collected and recorded. This tool does not enforce CLS=0; final reporting must use observed values and avoid claiming a universal zero threshold.',
  'Overflow checks use the three requested viewports, page identity and a one CSS-pixel numerical tolerance; report measured widths rather than implying every browser/device was covered.'
 ],
 'review_boundaries':[
  'This is not a full harness certification, all-P0 result, complete accessibility audit or real-device check.',
  'The earlier busy await-click/navigation observation error is handled by the verification owner; this tail review neither fixes nor reclassifies product behavior.',
  'No coverage was expanded.'
 ]}
(stage/'docs-work/audit-browser-tail.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'scope':'read-only browser tail review','blocking_findings':0,'tail_sha256':report['reviewed_tail_sha256']},ensure_ascii=False))
