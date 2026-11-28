from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
import hashlib,json,subprocess,sys
ROOT=Path('D:/Github Projects/CSUCampusCraft');STAGE=Path(__file__).resolve().parent.parent
BASE='db87f1edb56962867868a72f650dcd4f7c6c2fa5';EXCLUDED='docs/CSUCampusCraft-启动指南-TRAE.docx'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return subprocess.check_output(['git','-c','core.quotepath=false',*a],cwd=ROOT)
class Template(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.items=[];self.text=[];self.events=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs);protected={k:v for k,v in attrs if k.startswith('data-') or k in ('id','name','method','action') or k.startswith('th:') and k not in ('th:class','th:classappend')}
        if protected:self.items.append({'tag':tag,'attrs':protected})
        self.events.append(('start',tag,{k:v for k,v in attrs if k!='class' and not k.startswith('data-ef-')}))
    handle_startendtag=handle_starttag
    def handle_endtag(self,t):self.events.append(('end',t))
    def handle_data(self,t):
        t=' '.join(t.split())
        if t:self.text.append(t);self.events.append(('text',t))
def extract(raw):
    t=Template();text=raw.decode('utf-8-sig').replace('\r\n','\n');t.feed(text)
    footer=''.join(__import__('re').findall(r'<footer\b[\s\S]*?</footer>',text))
    return {'elements':t.items,'text':t.text,'footer_sha256':sha(footer.encode())}
mode=sys.argv[1]
if mode=='before':
    assert git('branch','--show-current').strip()==b'feat/ui-motion'
    assert git('rev-parse','HEAD').decode().strip()==BASE
    assert not git('status','--porcelain','--untracked-files=no')
    untracked=[p for p in git('ls-files','--others','--exclude-standard','-z').decode().split('\0') if p]
    assert untracked==[EXCLUDED],untracked
    files=[p for p in git('ls-files','-z').decode().split('\0') if p]
    dest=STAGE/'baseline';dest.mkdir(exist_ok=True);assert not (dest/'tracked-sha256.json').exists()
    (dest/'tracked-sha256.json').write_text(json.dumps({p:sha((ROOT/p).read_bytes()) for p in files},ensure_ascii=False,indent=2),encoding='utf-8')
    templates=[p for p in files if '/src/main/resources/templates/' in p and p.endswith('.html')]
    for ref,label in ((BASE,'static'),('main','main')):
        data={p:extract(git('show',ref+':'+p)) for p in templates}
        (dest/f'selectors-{label}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    (dest/'identity.json').write_text(json.dumps({'static_sha':BASE,'main_sha':git('rev-parse','main').decode().strip(),'excluded_untracked':EXCLUDED,'excluded_sha256':sha((ROOT/EXCLUDED).read_bytes()),'tracked_worktree_clean':True,'templates':len(templates)},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'tracked_files':len(files),'templates':len(templates),'untracked_excluded':EXCLUDED},ensure_ascii=False))
else:
    beforedir=STAGE/'baseline';report={'comparisons':{}}
    for label in ('main','static'):
        before=json.loads((beforedir/f'selectors-{label}.json').read_text(encoding='utf-8'));rows=[];after={}
        for path,old in before.items():
            p=(STAGE/'candidate'/path) if mode=='candidate' and (STAGE/'candidate'/path).exists() else ROOT/path
            new=extract(p.read_bytes());after[path]=new;pool=list(new['elements']);lost=[]
            for item in old['elements']:
                index=next((i for i,v in enumerate(pool) if v['tag']==item['tag'] and all(v['attrs'].get(k)==value for k,value in item['attrs'].items())),None)
                if index is None:lost.append(item)
                else:pool.pop(index)
            missing=Counter(old['text'])-Counter(new['text'])
            rows.append({'file':path,'original_elements':len(old['elements']),'missing_or_changed':lost,'original_text_missing':dict(missing),'footer_unchanged':old['footer_sha256']==new['footer_sha256']})
        result={'missing_or_changed_count':sum(len(x['missing_or_changed']) for x in rows),'original_text_missing_count':sum(sum(x['original_text_missing'].values()) for x in rows),'footer_changed_count':sum(not x['footer_unchanged'] for x in rows),'files':rows}
        report['comparisons'][label]=result
    identity=json.loads((beforedir/'identity.json').read_text(encoding='utf-8'))
    report.update({'baseline':identity,'excluded_file_unchanged':sha((ROOT/EXCLUDED).read_bytes())==identity['excluded_sha256'],'new_attribute_policy':'Only new visual data-ef-* / classes and motion script load; original business attributes and footer remain immutable.'})
    out=STAGE/('candidate-contracts.json' if mode=='candidate' else 'selector-preservation.json');out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    (STAGE/'selectors-after.json').write_text(json.dumps(after,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'comparisons':{k:{f:v for f,v in x.items() if f!='files'} for k,x in report['comparisons'].items()},'excluded_file_unchanged':report['excluded_file_unchanged']}))
    assert all(x['missing_or_changed_count']==x['original_text_missing_count']==x['footer_changed_count']==0 for x in report['comparisons'].values())
    assert report['excluded_file_unchanged']
