from pathlib import Path
import hashlib,json,re

stage=Path(__file__).resolve().parent.parent
base=stage/'verification/focus-supplement-attempt3'
raw=json.loads((base/'result.json').read_text(encoding='utf8'))
assert raw['testedSha']=='4031e435460fa04fbcba3508be0406d697f9cd2f'
def luminance(css):
    rgb=[int(x)/255 for x in re.findall(r'\d+',css)[:3]]
    linear=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb]
    return sum(a*b for a,b in zip(linear,[.2126,.7152,.0722]))
def contrast(a,b):
    x,y=sorted([luminance(a),luminance(b)])
    return round((y+.05)/(x+.05),3)
samples=[]
for s in raw['samples']:
    b=(base/s['file']).read_bytes();physical=hashlib.sha256(b).hexdigest();assert physical==s['sha256']
    assert s['text']==s['visualLabel']=='搜索'
    samples.append({'file':s['file'],'sha256':physical,'theme':s['theme'],'target_ms':s['targetMs'],'sampled_at_ms':s['sampledAtMs'],'captured_at_ms':s['capturedAtMs'],'focus_visible':s['focusVisible'],'original_text_matches_visual_label':True,'original_foreground_background_ratio':contrast(s['outer']['color'],s['outer']['background']),'overlay_foreground_background_ratio':contrast(s['overlay']['color'],s['overlay']['background']),'manual_visual_observation':'Inspected image: single readable 搜索 label, focus ring visible on the currently painted face; no label clipping/duplication observed in this crop.'})
report={'kind':'independent-six-frame-visual-sampling','tested_sha':raw['testedSha'],'reviewer':'Codex AI source/visual audit, not human sign-off','scope':'Only the six actual keyboard-focus search-button crops listed; does not establish all controls/pages, exact frame time, all animations or screen-reader behavior. Target/sample/capture times are kept separate. Contrast values use captured computed-style colors, not a complete accessibility audit.','samples':samples,'result':'Six inspected samples show readable single labels and visible contrasting focus outlines.'}
(stage/'docs-work/audit-visual-focus.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'samples':len(samples),'original_ratios':sorted(set(s['original_foreground_background_ratio'] for s in samples)),'overlay_ratios':sorted(set(s['overlay_foreground_background_ratio'] for s in samples)),'all_physical_hashes_match':True},ensure_ascii=False))
