from pathlib import Path
from html.parser import HTMLParser
import json,re
ROOT=Path('D:/Github Projects/CSUCampusCraft');STAGE=Path(__file__).resolve().parent.parent
reveal={'graduation-banner','catalog-detail-main','auth-panel','cart-summary','checkout-overview','checkout-shipping','payment-order-summary','payment-choice','order-overview','order-pending-actions','dashboard-module-panel'}
stagger={'catalog-grid','catalog-gallery','theme-list','dashboard-count-grid','dashboard-module-grid'}
number={'dashboard-count-value','product-price','orders-money','cart-money','checkout-money'}
notice={'alert','ef-notice','error-summary','field-error'}
class Annotator(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True);self.text=text;self.offsets=[0]
        for m in re.finditer('\n',text):self.offsets.append(m.end())
        self.changes=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs);classes=set(d.get('class','').split());new={}
        if 'data-page-id' in d or 'error-page' in classes:
            page=d.get('data-page-id');new['data-ef-page']='showcase' if page=='U01' else 'console' if page=='A02' else 'reading'
        if classes&reveal:new['data-ef-reveal']=''
        if classes&stagger or tag=='tbody':new['data-ef-stagger']=''
        if classes&number:new['data-ef-number']=''
        if classes&notice:new['data-ef-notice']=''
        if tag=='details':new['data-ef-disclosure']=''
        if not new:return
        assert not set(new)&d.keys()
        raw=self.get_starttag_text();line,col=self.getpos();start=self.offsets[line-1]+col
        end=len(raw)-2 if raw.endswith('/>') else len(raw)-1
        add=''.join(' '+k+('="'+v+'"' if v else '') for k,v in new.items())
        self.changes.append((start,start+len(raw),raw[:end]+add+raw[end:]))
    handle_startendtag=handle_starttag

files=[]
for app in ('user','admin'):
    folder=ROOT/f'csucampuscraft-{app}/src/main/resources/templates'
    for p in sorted(folder.rglob('*.html')):
        raw=p.read_bytes();nl='\r\n' if b'\r\n' in raw else '\n';text=raw.decode().replace('\r\n','\n')
        parser=Annotator(text);parser.feed(text)
        for a,b,value in sorted(parser.changes,reverse=True):text=text[:a]+value+text[b:]
        if p.name=='layout.html' and p.parent.name=='fragments':
            original='<script defer th:src="@{/js/app.js}"></script>';assert text.count(original)==1
            text=text.replace(original,'<script defer th:src="@{/js/motion.js}"></script>\n    '+original)
        if p==folder/'home.html' and app=='user':
            old='<p class="ef-wordmark" aria-hidden="true">CAMPUS<br><span>CRAFT.</span></p>';assert text.count(old)==1
            text=text.replace(old,'<p class="ef-wordmark" aria-hidden="true"><span class="ef-wordmark-main">CAMPUS</span><br><span class="ef-wordmark-secondary">CRAFT.</span></p>')
        updated=text.replace('\n',nl).encode()
        if updated!=raw:
            dest=STAGE/'candidate'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(updated);files.append({'file':p.relative_to(ROOT).as_posix(),'added_visual_markers':len(parser.changes)})
(STAGE/'template-candidates.json').write_text(json.dumps(files,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'changed_templates':len(files),'visual_annotation_nodes':sum(x['added_visual_markers'] for x in files)},ensure_ascii=False))
