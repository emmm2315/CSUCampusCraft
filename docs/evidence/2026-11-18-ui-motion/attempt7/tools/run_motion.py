from pathlib import Path
import json,os,sys,traceback
from motion_harness import UIHarness,TABLES,RUNTIME,scanner_regression
from functional import functional
HERE=Path(__file__).resolve().parent;REPO=Path('D:/Github Projects/CSUCampusCraft')
def normalize(h,f):
    o=h.order(f['order']['orderNo']);items=[{k:v for k,v in r.items() if k not in ('id','orderId')} for r in h.state()['sales_order_item'].values() if r['orderId']==o['id']]
    return dict(status=o['status'],total=o['totalAmount'],paymentMethod=o['paymentMethod'],items=items,products={str(p):{k:h.product(p)[k] for k in ('sku','stock','version','price','status')} for p in (f['note'],f['gift'])},cart=[{k:r[k] for k in ('userId','productId','quantity','version')} for r in h.cartrows(1)],dashboard=f['dashboard'],sevenCounts=[h.snapshot()[t]['rows'] for t in TABLES])
def main():
 phase,sha,attempt=sys.argv[1:4];h=UIHarness(HERE,REPO,sha,attempt);error=None;h.result.update(phase=phase,scope='Fresh UI-motion baseline and exact-SHA bounded business regression; no historical result reuse')
 try:
  for p in HERE.iterdir():
   if p.is_file() and p.suffix in ('.py','.cjs','.json'):h.save('tools/'+p.name,p.read_bytes())
  h.save('scanner-self-test.json',json.dumps(scanner_regression(),indent=2))
  h.initialize();h.app_overrides['SPRING_PROFILES_ACTIVE']='verification';h.create_schema('csucampuscraft','demo');h.start_apps()
  if phase=='after':
   preflight_user,_=h.login(username='alice');pre_env=os.environ.copy();pre_env.update(UI_PLAYWRIGHT=str(RUNTIME/'node/node_modules/playwright'),UI_OUT=str(h.evidence/'busy-preflight'),UI_USER_BASE=h.base('u'),UI_USER_COOKIE=preflight_user.cookie('u'),UI_SHA=sha)
   a=h.snapshot();sa=h.state();probe=h.command([RUNTIME/'node/bin/node.exe',HERE/'busy_probe.cjs'],env=pre_env,timeout=60);b=h.snapshot();sb=h.state();h.db_pair('busy-preflight-same-quantity',a,sa,b,sb,observation='Actual held native POST, temporary network delay only')
   h.save('busy-preflight-stdout.log',probe.stdout.decode('utf-8',errors='replace'));h.save('busy-preflight-stderr.log',probe.stderr.decode('utf-8',errors='replace'));h.check('busy preflight real pending then303',probe.returncode==0);h.check('busy preflight seven tables unchanged',a==b)
  f=functional(h)
  h.add(f['user'],f['note'],2);h.add(f['user'],f['gift'],1);norm=normalize(h,f);h.save('normalized-business.json',json.dumps(norm,ensure_ascii=False,indent=2))
  with h.case('UI-REGRESSION','browser'):
   fixture={'bases':{'u':h.base('u'),'a':h.base('a')},'sourceSha':sha,'phase':phase,'note':f['note'],'gift':f['gift'],'orderNo':f['order']['orderNo'],'pendingOrderNo':f['pending'],'paidOrderNo':h.rows("SELECT order_no FROM sales_order WHERE status='PAID' ORDER BY id LIMIT 1").strip()}
   h.save('browser-fixture.json',json.dumps(fixture,indent=2))
   helper=HERE/('before.cjs' if phase=='before' else 'motion_browser.cjs')
   env=os.environ.copy();env.update(UI_PLAYWRIGHT=str(RUNTIME/'node/node_modules/playwright'),UI_FIXTURE=str(h.evidence/'browser-fixture.json'),UI_OUT=str(h.evidence/'browser'),UI_USER_COOKIE=f['user'].cookie('u'),UI_ADMIN_COOKIE=f['admin'].cookie('a'),CSU_UI_USER_BASE=h.base('u'),CSU_UI_USERNAME='alice',CSU_UI_PASSWORD=h.password)
   a=h.snapshot();sa=h.state();p=h.command([RUNTIME/'node/bin/node.exe',helper],env=env,timeout=900);b=h.snapshot();sb=h.state();h.db_pair('browser-complete-batch',a,sa,b,sb,observation='Actual whole browser batch; core functional HTTP separately has per-request snapshots')
   h.save('browser-stdout.log',p.stdout.decode('utf-8',errors='replace'));h.save('browser-stderr.log',p.stderr.decode('utf-8',errors='replace'))
   h.check('real browser helper exit0',p.returncode==0);h.check('browser whole-batch seven-table no write',a==b)
   report=json.loads((h.evidence/'browser/result.json').read_text(encoding='utf-8'));h.check('real browser observations pass',report['overall']=='PASS')
   if phase=='after':
    old=json.loads((HERE/'evidence/attempt1/normalized-business.json').read_text(encoding='utf-8'));h.save('before-after-business.json',json.dumps({'overall':'PASS' if norm==old else 'FAIL','before':old,'after':norm},indent=2));h.check('before and after normalized business identical',norm==old)
 except BaseException as exc:error=exc;h.save('failure.txt',traceback.format_exc());print(type(exc).__name__+': '+str(exc),flush=True)
 finally:r=h.finish(error);print('MOTION_RESULT '+str(h.evidence/'result.json')+' '+r['overall'],flush=True)
 return 0 if r['overall']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
