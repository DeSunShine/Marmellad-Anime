"""Inspect local, authorized files using ffprobe and prepare mpv playback without re-encoding."""
import json, subprocess, pathlib, math, hashlib

def probe(path):
    path=pathlib.Path(path).resolve(strict=True)
    if not path.is_file():raise ValueError('Expected local file')
    output=subprocess.run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)],check=True,capture_output=True,text=True,timeout=30)
    d=json.loads(output.stdout)
    streams=d.get('streams',[])
    duration=float(d.get('format',{}).get('duration') or 0)
    if not math.isfinite(duration) or duration<=0:raise ValueError('Unknown duration')
    return {'path':str(path),'duration':duration,'video':[s for s in streams if s.get('codec_type')=='video'],'audio':[s for s in streams if s.get('codec_type')=='audio']}

def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def player_args(video_path, audio_path=None, approval=None, delay=0.0):
    video=probe(video_path)
    if not video['video']:raise ValueError('No video stream')
    args=['mpv','--no-config']
    if audio_path is not None:
        audio=probe(audio_path)
        if not audio['audio']:raise ValueError('No external audio stream')
        if not isinstance(approval,dict) or approval.get('sync_verified') is not True or approval.get('video_sha256')!=sha256(video['path']) or approval.get('audio_sha256')!=sha256(audio['path']):
            raise ValueError('Exact file pair must be manually verified for sync first')
        if not math.isfinite(delay) or abs(delay)>10:raise ValueError('Unexpected audio delay')
        if abs(video['duration']-audio['duration'])>2:raise ValueError('Duration differs; inspect cuts before playback')
        # MPV selects the external audio via audio-file-auto=no and explicit audio-file.
        args+=['--audio-file='+audio['path'],'--audio-file-auto=no','--audio-delay='+str(delay),'--aid=auto']
    return args+['--',video['path']]
