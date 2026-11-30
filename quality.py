"""Deterministic ranking of already accessible, measured video candidates."""
def select(candidates, mode='maximum', bandwidth_mbps=None):
    mode=mode.lower()
    if mode not in ('maximum','smart','fast','manual'):raise ValueError('unknown mode')
    usable=[c for c in candidates if c.get('available') is True and c.get('verified') is True and c.get('height',0)>0 and c.get('bitrate_mbps',0)>0]
    if mode=='manual':return usable
    if mode in ('smart','fast'):
        if not bandwidth_mbps or bandwidth_mbps<=0:raise ValueError('measured bandwidth required')
        margin=0.65 if mode=='smart' else 0.35
        usable=[c for c in usable if c['bitrate_mbps']<=bandwidth_mbps*margin]
    # Original/untouched sources rank above re-encoded sources at equal resolution.
    # Bitrate alone cannot establish perceptual quality across codecs.
    return sorted(usable,key=lambda c:(c['height'],bool(c.get('original')),c['bitrate_mbps']),reverse=True)
