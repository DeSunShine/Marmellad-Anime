"""Local audio-choice planning for authorized media; no downloading or unverified track muxing."""
def available_audio(video, tracks):
    """Separate embedded audio from manually validated external tracks.
    Embedded tracks use the exact video ID. External audio must be explicitly
    verified against the exact target cut, episode and video ID.
    """
    required=('title_id','episode','video_id')
    if any(video.get(k) is None for k in required):
        raise ValueError('Video identity incomplete')
    result=[]
    for t in tracks:
        if t.get('language','').lower() not in ('ru','rus','russian'):continue
        if any(t.get(k)!=video[k] for k in required):continue
        if t.get('kind')=='embedded':
            result.append(t.copy())
        elif t.get('kind')=='external' and t.get('sync_verified') is True and t.get('cut_id') and t['cut_id']==video.get('cut_id'):
            result.append(t.copy())
    return result

def choose_audio(video, tracks, ratings, preferred=None):
    """Ratings must refer to this title. Unknown scores are not invented."""
    choices=available_audio(video,tracks)
    scores={r['studio'].casefold():r for r in ratings if r.get('title_id')==video['title_id'] and r.get('review_count',0)>0}
    def key(t):
        studio=t.get('studio','').casefold()
        r=scores.get(studio)
        return (bool(preferred and studio==preferred.casefold()),bool(r),r['score'] if r else 0,r['review_count'] if r else 0,t['kind']=='embedded')
    return sorted(choices,key=key,reverse=True)
