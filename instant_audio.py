"""Independent audio and video selection for inspected, authorized media.

Inventory entries must be supplied by a trusted operator or media inspector.
No scraping, downloading, inferred studio identities, or invented ratings.
A track's dub_id identifies a specific dubbing edition, not just its studio.
"""
from collections import defaultdict
import math
from dubrank import rank

def _number(x,low,high):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and low<=x<=high

def _language(s):
    return {'ru':'ru','rus':'ru','russian':'ru','ru-ru':'ru','русский':'ru','ja':'ja','jpn':'ja','jp':'ja','japanese':'ja'}.get(str(s).strip().lower())

def catalog(title_id,episode,videos,tracks,approvals):
    """Return all verified playable dub editions plus explicit unresolved entries.
    Track and video IDs must refer to immutable inspected representations.
    Approval binds exact IDs and includes full timeline validation.
    """
    videos={v['id']:v for v in videos if v.get('authorized') is True and v.get('playable') is True and v.get('title_id')==title_id and v.get('episode')==episode and v.get('id')}
    pairs={(a.get('video_id'),a.get('track_id')):a for a in approvals if a.get('timeline_verified') is True and a.get('audio_identity_verified') is True and _number(a.get('offset_ms'),-10000,10000) and _number(a.get('residual_ms'),0,40)}
    groups=defaultdict(list); unresolved=[]; seen=set()
    for t in tracks:
        if t.get('authorized') is not True or t.get('title_id')!=title_id or t.get('episode')!=episode:continue
        lang=_language(t.get('language'))
        if lang not in ('ru','ja'):continue
        tid=t.get('id');dub=t.get('dub_id')
        if not tid or tid in seen:continue
        seen.add(tid)
        if not dub or t.get('identity_verified') is not True or not t.get('studio'):
            unresolved.append({'track_id':tid,'reason':'unverified_identity','language':lang});continue
        count=0
        for vid,v in videos.items():
            embedded=t.get('kind')=='embedded' and t.get('video_id')==vid
            a=pairs.get((vid,tid))
            if not embedded and not a:continue
            groups[(lang,dub)].append({'track_id':tid,'video_id':vid,'studio':t['studio'],'kind':'embedded' if embedded else 'external','offset_ms':0 if embedded else a['offset_ms'],'codec':t.get('codec'),'channels':t.get('channels'),'lossless':t.get('lossless') is True})
            count+=1
        if not count:unresolved.append({'track_id':tid,'reason':'no_verified_pair','language':lang})
    entries=[]
    for (lang,dub),pairs_ in groups.items():
        names={p['studio'] for p in pairs_}
        if len(names)!=1:
            unresolved.append({'dub_id':dub,'reason':'conflicting_studio_identity','language':lang});continue
        entries.append({'dub_id':dub,'language':lang,'studio':next(iter(names)),'pairs':pairs_})
    return {'title_id':title_id,'episode':episode,'dubs':sorted(entries,key=lambda d:(d['language']!='ru',d['studio'].casefold(),d['dub_id'])),'unresolved':unresolved}

def select_dub(cat, reviews=(), preferred_id=None, requested_id=None):
    """Manual choice never silently falls back. Auto honors saved edition first.
    Studio reviews are a limited preference signal, not proof of translation quality.
    """
    dubs=cat['dubs']
    if requested_id is not None:
        return next((d for d in dubs if d['dub_id']==requested_id),None)
    ru=[d for d in dubs if d['language']=='ru']
    if not ru:return None
    if preferred_id:
        preferred=next((d for d in ru if d['dub_id']==preferred_id),None)
        if preferred:return preferred
    ratings={r['studio'].casefold():r for r in rank(reviews,cat['title_id'])}
    def key(d):
        r=ratings.get(d['studio'].casefold())
        return (-(r['score'] if r else -1),-(r['review_count'] if r else 0),d['studio'].casefold(),d['dub_id'])
    return sorted(ru,key=key)[0]

def quality_options(cat,dub_id,videos):
    """Expose only video versions compatible with the selected dubbing edition."""
    d=next((d for d in cat['dubs'] if d['dub_id']==dub_id),None)
    if d is None:return []
    allowed={p['video_id'] for p in d['pairs']}
    return [v for v in videos if v.get('id') in allowed and v.get('authorized') is True and v.get('playable') is True]

def audio_change(cat,current_video_id,target_dub_id,position,video_duration):
    """Plan a manual audio change at current position. Never silently change video.
    A player must actually select or attach the track and validate decoder readiness.
    """
    if not _number(video_duration,.001,86400) or not _number(position,0,video_duration):raise ValueError('Invalid playback position')
    d=next((d for d in cat['dubs'] if d['dub_id']==target_dub_id),None)
    if d is None:return {'status':'unavailable'}
    pairs=[p for p in d['pairs'] if p['video_id']==current_video_id]
    if not pairs:return {'status':'incompatible_video','compatible_video_ids':sorted({p['video_id'] for p in d['pairs']})}
    p=sorted(pairs,key=lambda p:(p['kind']!='embedded',not p['lossless'],p['track_id']))[0]
    audio_pos=position+p['offset_ms']/1000
    if audio_pos<0:return {'status':'outside_aligned_range'}
    return {'status':'prepare','video_id':current_video_id,'dub_id':target_dub_id,'track_id':p['track_id'],'video_position':position,'audio_position':audio_pos,'kind':p['kind']}
