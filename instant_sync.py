"""Offline alignment of authorized local media. Not a player or network proxy."""
from dataclasses import dataclass
from pathlib import Path
import math, subprocess
import numpy as np

STEP = .5
RATE = 8000
MAX_SECONDS = 120
N = 32
DCT = np.cos(np.pi / N * (np.arange(N)+.5)[None,:] * np.arange(8)[:,None])
BANDS = np.geomspace(100, 3800, 25)

@dataclass(frozen=True)
class Samples:
    video: np.ndarray
    audio: np.ndarray
    informative: np.ndarray

@dataclass(frozen=True)
class Alignment:
    offset: float
    video_score: float
    audio_score: float
    overlap: float
    margin: float


def _decode(path, args, limit):
    p=Path(path).resolve(strict=True)
    if not p.is_file(): raise ValueError('Local file required')
    cmd=['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(p),'-t',str(limit),*args,'pipe:1']
    return subprocess.run(cmd,check=True,capture_output=True,timeout=90).stdout


def extract(path, seconds=60, audio_index=0):
    if not 10<=seconds<=MAX_SECONDS or not isinstance(audio_index,int) or audio_index<0: raise ValueError('Invalid sample request')
    raw=_decode(path,['-map','0:v:0','-an','-vf','fps=2,scale=32:32:flags=area,format=gray','-pix_fmt','gray','-f','rawvideo'],seconds)
    frames=np.frombuffer(raw,np.uint8).reshape(-1,N,N).astype(float)
    coeff=(DCT @ frames @ DCT.T).reshape(-1,64)[:,1:]
    video=coeff>np.median(coeff,axis=1,keepdims=True)
    pcm=np.frombuffer(_decode(path,['-map',f'0:a:{audio_index}','-vn','-ac','1','-ar',str(RATE),'-f','s16le'],seconds),dtype='<i2').astype(float)/32768
    n=RATE//2
    count=min(len(frames),len(pcm)//n)
    if count<20:raise ValueError('Insufficient decoded audio/video')
    pcm=pcm[:count*n].reshape(count,n)
    spectrum=np.abs(np.fft.rfft(pcm*np.hanning(n),axis=1))**2
    freqs=np.fft.rfftfreq(n,1/RATE)
    feat=np.stack([np.log1p(spectrum[:,(freqs>=a)&(freqs<b)].sum(axis=1)) for a,b in zip(BANDS[:-1],BANDS[1:])],axis=1)
    feat-=feat.mean(axis=1,keepdims=True)
    norm=np.linalg.norm(feat,axis=1)
    audio=feat/np.maximum(norm[:,None],1e-9)
    informative=(frames[:count].std(axis=(1,2))>8)&(np.sqrt(np.mean(pcm**2,axis=1))>.005)&(norm>1)
    return Samples(video[:count],audio,informative)


def align(a,b,max_offset=10):
    """Find one constant time offset. Reject ambiguous, silent or edited matches.
    Result is coarse (0.5 s), not sample-accurate permission to switch.
    """
    if not 0<=max_offset<=20:raise ValueError('Invalid offset bound')
    scores=[]
    for k in range(-round(max_offset/STEP),round(max_offset/STEP)+1):
        i=max(0,-k);j=max(0,k);n=min(len(a.video)-i,len(b.video)-j)
        if n<20:continue
        av=a.video[i:i+n];bv=b.video[j:j+n];aa=a.audio[i:i+n];ba=b.audio[j:j+n]
        mask=a.informative[i:i+n]&b.informative[j:j+n]
        if mask.sum()<20 or mask.mean()<.7:continue
        vs=1-np.mean(av!=bv,axis=1);au=np.sum(aa*ba,axis=1)
        # Require match across each third rather than just the opening.
        blocks=[x for x in np.array_split(np.arange(n),3) if mask[x].sum()>=4]
        if len(blocks)!=3:continue
        v=min(float(vs[x][mask[x]].mean()) for x in blocks)
        u=min(float(au[x][mask[x]].mean()) for x in blocks)
        scores.append((.5*(v+u),k,v,u,n*STEP))
    if not scores:return None
    scores.sort(reverse=True);best=scores[0]
    other=max((s[0] for s in scores[1:] if abs(s[1]-best[1])>=1),default=-1)
    margin=best[0]-other
    if best[2]<.86 or best[3]<.88 or margin<.035:return None
    return Alignment(best[1]*STEP,best[2],best[3],best[4],margin)


def switch_allowed(*, alignment, fine_sync_ms, decoded_ready, buffered_seconds, same_audio_verified, timeline_verified, position_error_ms):
    """Conservative gate; player must independently attest decoder and fine alignment.
    No switch on coarse fingerprints alone. No actual player integration here.
    """
    if alignment is None or not all(v is True for v in (decoded_ready,same_audio_verified,timeline_verified)):return False
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in (fine_sync_ms,buffered_seconds,position_error_ms)):return False
    return abs(fine_sync_ms)<=40 and buffered_seconds>=3 and abs(position_error_ms)<=40


@dataclass(frozen=True)
class FineAlignment:
    offset_ms: float
    drift_ms: float
    min_correlation: float


def pcm_for_sync(path, seconds=60, audio_index=0):
    if not 10<=seconds<=MAX_SECONDS or not isinstance(audio_index,int) or audio_index<0:raise ValueError('Invalid sample request')
    return np.frombuffer(_decode(path,['-map',f'0:a:{audio_index}','-vn','-ac','1','-ar',str(RATE),'-f','s16le'],seconds),dtype='<i2').astype(float)/32768


def refine_audio(a,b,coarse_offset,rate=RATE):
    """Estimate fine offset and drift at three disjoint anchors. Ambiguity fails closed."""
    a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float)
    if a.ndim!=1 or b.ndim!=1 or not np.isfinite(a).all() or not np.isfinite(b).all():return None
    if rate!=RATE or not math.isfinite(coarse_offset) or abs(coarse_offset)>20:return None
    center=round(coarse_offset*rate); radius=round(.35*rate); w=rate
    lo=max(0,radius-center);hi=min(len(a)-w,len(b)-w-center-radius)
    if hi-lo<3*w:return None
    anchors=np.linspace(lo,hi,3).astype(int); offsets=[]; scores=[]
    for i in anchors:
        x=a[i:i+w].copy();x-=x.mean();xn=np.linalg.norm(x)
        if xn<.005*math.sqrt(w):return None
        j=i+center-radius;y=b[j:j+w+2*radius]
        nfft=1<<(len(y)+w-2).bit_length()
        corr=np.fft.irfft(np.fft.rfft(y,nfft)*np.fft.rfft(x[::-1],nfft),nfft)[w-1:len(y)]
        sy=np.r_[0,np.cumsum(y)];ss=np.r_[0,np.cumsum(y*y)]
        variance=np.maximum(ss[w:]-ss[:-w]-(sy[w:]-sy[:-w])**2/w,0)
        vals=corr/(xn*np.maximum(np.sqrt(variance),1e-12))
        peak=int(np.argmax(vals));score=float(vals[peak]);mask=np.abs(np.arange(len(vals))-peak)>round(.04*rate)
        second=float(np.max(vals[mask])) if mask.any() else -1
        if score<.8 or score-second<.05:return None
        offsets.append((j+peak-i)*1000/rate);scores.append(score)
    drift=max(offsets)-min(offsets)
    if drift>20:return None
    return FineAlignment(float(np.median(offsets)),float(drift),min(scores))
