from pathlib import Path
import hashlib,json

stage=Path(__file__).resolve().parent.parent
base=stage/'verification/evidence/attempt7/browser/media'
names=['01-home-entry','02-list-stagger','03-button-wipe','04-row-hover','05-theme-reveal','06-error-notice','07-real-submit-state','08-disclosure-open-close']
clips=[];total=0
sha=lambda b:hashlib.sha256(b).hexdigest()
for name in names:
    x=json.loads((base/(name+'.json')).read_text(encoding='utf8'))
    video=(base/x['video']).read_bytes()
    assert sha(video)==x['videoSha256'] and len(video)==x['bytes']
    frames=x['frames'];assert len(frames)==x['frameCount'] and len(frames)>1
    times=[f['timestamp'] for f in frames]
    assert all(b>=a for a,b in zip(times,times[1:]))
    unique=len(set(f['sha256'] for f in frames))
    assert unique==x['uniqueVisualFrames'] and unique>1
    for f in x['keyFrames']:assert sha((base/f['path']).read_bytes())==f['sha256']
    total+=len(video)
    clips.append({'name':name,'video_sha256':sha(video),'bytes':len(video),'encoded_duration_ms':x['durationMs'],'frame_count':len(frames),'unique_recorded_frame_hashes':unique,'timestamp_sequence_monotonic':True,'recorded_source_viewports':sorted(set((f['metadata']['deviceWidth'],f['metadata']['deviceHeight']) for f in frames)),'source_frames_span_ms':frames[-1]['relativeMs']-frames[0]['relativeMs'],'all_saved_keyframe_hashes_verified':True})
busy=json.loads((base/'07-real-submit-state.json').read_text(encoding='utf8'))
b=busy['info'];assert b['state']['busy']=='true' and b['state']['label']==b['state']['mirror']=='处理中…'
assert any(a['name']=='ef-motion-busy' and a['iterations']=='Infinity' for a in b['state']['motion'])
assert b['actualPostStatus']==303 and b['after']['busyCount']==0
pending=next(f for f in busy['keyFrames'] if f['path']=='07-real-submit-state-frame-3.jpg')
details=json.loads((base/'08-disclosure-open-close.json').read_text(encoding='utf8'))['info']
assert details['open']['open'] and not details['final']
assert any(a['duration']==280 for a in details['open']['active']) and 180 in details['closing']['animations']
report={'kind':'independent-final-media-metadata-and-selected-visual-review','tested_sha':'4031e435460fa04fbcba3508be0406d697f9cd2f','source_attempt':'attempt7','reviewer':'Codex AI; not human review/sign-off','scope':'Verified physical WebM/keyframe hashes, monotonic recorded frame timestamps and multiple frame hashes for all eight clips. Manually inspected the two selected final frames described below, plus the separately recorded six focus crops. Not a frame-by-frame playback certification, all-page visual audit or business test result.','clips':clips,'total_webm_bytes':total,'manual_final_samples':[{'path':'07-real-submit-state-frame-3.jpg','sha256':pending['sha256'],'recorded_relative_ms':pending['relativeMs'],'observation':'Actual first-row button visibly reads 处理中… once, with yellow diagonal stripes. Quantity, current price, row number and surrounding cart remain readable. Real submit-microtask state, held-route events, native303 and new busyCount0 establish state order; the still alone does not prove moving stripes.'},{'path':'08-disclosure-open-close-frame-1.jpg','sha256':sha((base/'08-disclosure-open-close-frame-1.jpg').read_bytes()),'observation':'Native cancellation disclosure is open with the original warning and separate confirmation button. The original summary text is not duplicated. No full recipient name/address/phone is visible in this selected crop. Actual open280/close180 observations and final closed state are recorded; a screenshot is not a substitute for the movement sequence.'}],'limits':['Distinct frame hashes establish real changing compositor frames, not the cause of every change; navigation, scroll and theme also produce changes.','Encoded clip duration, CDP relative capture time and actual authored animation duration are different quantities and are not substituted for each other.','Final reduced/noJS/layout/HTTP/SQL suite was still running when this media memo was written.'],'result':'Eight media files and saved keyframes match their raw metadata; selected final pending/disclosure frames show the intended states. Full-suite conclusion remains separate.'}
(stage/'docs-work/audit-final-media.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'clips':len(clips),'all_videos_and_keyframes_hash_verified':True,'all_frame_sequences_monotonic_and_unique_gt1':True,'total_webm_bytes':total,'manually_checked_final_frames':2},ensure_ascii=False))
