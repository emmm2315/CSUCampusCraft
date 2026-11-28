from pathlib import Path
import os,subprocess,time,json,hashlib,urllib.request,shutil
r=Path(r'C:/Users/Starmetor/.codex/visualizations/2026/11/10/01a1c2de-c7a6-7290-8ee3-510d0f746abe/ui-motion-2026-11-18/verification');out=r/'reduce-press-probe-attempt2';out.mkdir(exist_ok=True)
repo=Path(r'D:/Github Projects/CSUCampusCraft');jar=repo/'csucampuscraft-user/target/csucampuscraft-user-0.0.1-SNAPSHOT.jar';sha=hashlib.sha256(jar.read_bytes()).hexdigest();assert sha=='25b7c7ac933c690ed429e2d653fb22f8afcb9e691f95fbf02d9a99c790d66949'
runtime=Path(r'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1117-1425-0_26.1117.1425.0_x64__3k8sg7r9htsxt/dependencies');env=os.environ.copy();env.update(CSUCAMPUSCRAFT_DB_URL='jdbc:mysql://127.0.0.1:1/csucampuscraft',CSUCAMPUSCRAFT_DB_USER='unused_probe',CSUCAMPUSCRAFT_DB_PASSWORD='unused_probe_only',SPRING_PROFILES_ACTIVE='default',SPRING_SQL_INIT_MODE='never',UI_PLAYWRIGHT=str(runtime/'node/node_modules/playwright'),UI_PRESS_OUT=str(out),UI_USER_BASE='http://127.0.0.1:18080',UI_PAGE_PATH='/login',UI_BUTTON_SELECTOR='form[method=post] button[type=submit]',UI_SHA='4ca022377b6a698b5fde66579b5792701fbce1b9')
log=(out/'startup.log').open('wb');args=[r'C:/Users/Starmetor/.jdks/ms-21.0.12.1/bin/java.exe','-jar',str(jar),'--server.port=18080','--server.address=127.0.0.1'];p=subprocess.Popen(args,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW);result=dict(source_sha=env['UI_SHA'],jar_sha256=sha,pid=p.pid,port=18080,scope='Pure GET login; datasource deliberately unavailable to avoid any database write; no business regression claimed',args=args)
try:
 for _ in range(100):
  try:
   if urllib.request.urlopen('http://127.0.0.1:18080/login',timeout=1).status==200:break
  except Exception:time.sleep(.2)
 else:raise RuntimeError('Pure-login probe unavailable')
 q=subprocess.run([str(runtime/'node/bin/node.exe'),str(r/'reduce_press.cjs')],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60);(out/'node.log').write_bytes(q.stdout);print(q.stdout.decode('utf-8',errors='replace'))
 shutil.copy2(r/'reduce_press.cjs',out/'tool.cjs')
finally:
 p.terminate();p.wait(10);log.close();result['owned_process_stopped']=p.poll() is not None;(out/'launch-cleanup.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
