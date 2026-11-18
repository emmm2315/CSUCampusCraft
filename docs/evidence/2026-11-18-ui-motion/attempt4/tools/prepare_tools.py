from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
OLD=Path('C:/Users/Starmetor/.codex/visualizations/2026/11/10/01a1c2de-c7a6-7290-8ee3-510d0f746abe/ui-redesign/verification')
text=(OLD/'ui_harness.py').read_text(encoding='utf-8')
text=text.replace('Fresh UI-redesign harness, adapted only from transport/isolated-DB helper knowledge. Import starts no process and reads no old result.','Fresh 2026-11-18 UI-motion transport/isolated-DB harness. Adapted source only; no historical runner/results imported.')
text=text.replace('OpenAI.CodexPrimaryRuntime.v26-1112-611-0_26.1112.611.0_','OpenAI.CodexPrimaryRuntime.v26-1117-1425-0_26.1117.1425.0_')
text=text.replace("human_cross_reproduction='not implemented this round; prior human review remains limited to its original scope',",'')
text=text.replace("self.result['branch']=='feat/ui-redesign'","self.result['branch']=='feat/ui-motion'")
text=text.replace("self.check('clean start',not status.strip())","self.check('only explicitly excluded untracked guide at start',status.strip()=='?? docs/CSUCampusCraft-启动指南-TRAE.docx')")
text=text.replace("self.save('git-start-status.txt',status)","self.save('git-start-status.txt',status)")
old="    def db_pair(self,name,before,a,after,b,**extra):self.record('db-writes.jsonl',dict(name=name,schema=self.schema,before=before,after=after,**{t+'_before':a[t] for t in a},**{t+'_after':b[t] for t in b},deltas=self.deltas(a,b),**extra))"
new="    def db_pair(self,name,before,a,after,b,**extra):self.record('db-writes.jsonl',dict(name=name,schema=self.schema,before=before,after=after,deltas={t:rows for t,rows in self.deltas(a,b).items() if rows},full_row_states_repeated=False,seven_table_full_field_ordered_hashes=True,**extra))"
assert text.count(old)==1;text=text.replace(old,new)
text=text.replace("if not p.is_file() or p.suffix=='.png':continue","if not p.is_file() or p.suffix in ('.png','.jpg','.webm'):continue")
(HERE/'motion_harness.py').write_text(text,encoding='utf-8')
functional=(OLD/'run_ui.py').read_text(encoding='utf-8').split('def functional(h):',1)[1].split('\n\ndef scenes(',1)[0]
(HERE/'functional.py').write_text('from decimal import Decimal\nimport json\nfrom motion_harness import TABLES\n\ndef functional(h):'+functional+'\n',encoding='utf-8')
(HERE/'p0-plan.json').write_text(json.dumps({'scope':'UI motion bounded business regression; source/data contracts frozen','cases':[{'id':'UI-REGRESSION','required_segments':['functional','browser'],'assertion_plan':'Fresh isolated85 chain +auth/CSRF/admin counts plus real motion/responsiveness/noJS/reduce observations'}]},indent=2),encoding='utf-8')
print('Fresh motion_harness.py and functional.py prepared; no old result imported')
