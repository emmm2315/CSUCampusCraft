"""Compare P1 template elements, form scopes and bindings with a local merge."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import json
import subprocess
import sys

P1 = '3f17d311542e5704844c2e9e60dcd95a2d4c93ce'
ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])
def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)

class Contract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.visual = Counter()
        self.text = []
        self.form = None
        self.submit_forms = 0
        self.scripts = []
    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == 'script':
            self.scripts.append(props.get('th:src') or props.get('src'))
            if props.get('th:src') == '@{/js/motion.js}':
                return
        if tag == 'form':
            self.submit_forms += 1
            self.form = self.submit_forms
        for key,value in attrs:
            if key.startswith('data-ef-'):
                self.visual[(tag,key,value)] += 1
        # Include every nonvisual attr (also literal URLs, all Thymeleaf
        # expressions, type, aria, min/max and disabled) as one ordered group.
        protected = sorted((key,value) for key,value in attrs if key!='class' and not key.startswith('data-ef-'))
        if protected or tag=='form':
            self.elements.append((tag,self.form,tuple(protected)))
    def handle_endtag(self,tag):
        if tag == 'form':
            self.form = None
    def handle_data(self, data):
        if data.strip():
            self.text.append(' '.join(data.split()))

def parse(data):
    view=Contract()
    view.feed(data.decode('utf-8-sig'))
    view.close()
    return view

paths=[p for p in git('ls-tree','-r','--name-only','-z',P1).decode().split('\x00') if '/src/main/resources/templates/' in p and p.endswith('.html')]
rows=[]
for path in paths:
    orig=git('show',P1+':'+path)
    curr=(ROOT/path).read_bytes()
    a,b=parse(orig),parse(curr)
    lost=Counter(a.elements)-Counter(b.elements)
    unexpected=Counter(b.elements)-Counter(a.elements)
    visual_lost=a.visual-b.visual
    rows.append(dict(path=path, originalProtectedElements=len(a.elements), originalProtectedAttributes=sum(len(x[2]) for x in a.elements), forms=a.submit_forms,
                     missingOrChanged=sum(lost.values()), extraNonvisual=sum(unexpected.values()), exactElementAndFormOrder=a.elements==b.elements,
                     originalTextPreserved=a.text==b.text, missingOriginalVisual=sum(visual_lost.values()),
                     visualAdded=sum((b.visual-a.visual).values()), motionScriptReferences=b.scripts.count('@{/js/motion.js}'),
                     lostExamples=[repr(k) for k in lost][:4],extraExamples=[repr(k) for k in unexpected][:4]))
result=dict(p1Sha=P1,templateCount=len(rows),originalProtectedElements=sum(r['originalProtectedElements'] for r in rows),
            originalProtectedAttributes=sum(r['originalProtectedAttributes'] for r in rows),forms=sum(r['forms'] for r in rows),
            missingOrRenamed=sum(r['missingOrChanged'] for r in rows),extraNonvisual=sum(r['extraNonvisual'] for r in rows),
            originalTextChanged=[r['path'] for r in rows if not r['originalTextPreserved']],
            orderOrFormScopeChanged=[r['path'] for r in rows if not r['exactElementAndFormOrder']],
            missingOriginalVisual=sum(r['missingOriginalVisual'] for r in rows),visualAdded=sum(r['visualAdded'] for r in rows),
            motionScriptReferences=sum(r['motionScriptReferences'] for r in rows))
result['overall']='PASS' if not any(result[k] for k in ['missingOrRenamed','extraNonvisual','originalTextChanged','orderOrFormScopeChanged','missingOriginalVisual']) and result['motionScriptReferences']==2 else 'FAIL'
print(json.dumps(result,ensure_ascii=True))
result['files']=rows
OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
sys.exit(result['overall']!='PASS')
