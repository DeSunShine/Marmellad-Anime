import tempfile, subprocess, unittest, pathlib, wave
import numpy as np
from instant_sync import extract,align,switch_allowed

def run(*args):subprocess.run(['ffmpeg','-nostdin','-v','error','-y',*map(str,args)],check=True,timeout=60)
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory(); p=pathlib.Path(cls.tmp.name); cls.p=p
    rng=np.random.default_rng(42)
    for name in ('a','b'):
        blocks=[]
        for f in rng.integers(200,2800,32):
            t=np.arange(4000)/8000;blocks.append(.3*np.sin(2*np.pi*f*t)+.1*np.sin(2*np.pi*(f/2)*t))
        with wave.open(str(p/(name+'.wav')),'wb') as w:w.setparams((1,2,8000,0,'NONE','not compressed'));w.writeframes((np.concatenate(blocks)*32767).astype('<i2').tobytes())
    run('-f','lavfi','-i','testsrc2=size=320x180:rate=24:duration=16','-i',p/'a.wav','-c:v','libx264','-threads','1','-c:a','aac','-shortest',p/'ref.mp4')
    run('-i',p/'ref.mp4','-vf','scale=160:90','-c:v','libx264','-crf','30','-threads','1','-c:a','aac','-b:a','32k',p/'low.mp4')
    run('-i',p/'ref.mp4','-vf','tpad=start_duration=2:start_mode=add,scale=160:90','-af','adelay=2000:all=1','-c:v','libx264','-threads','1','-c:a','aac',p/'offset.mp4')
    run('-i',p/'ref.mp4','-i',p/'b.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac',p/'dub.mp4')
    run('-i',p/'ref.mp4','-vf','hflip','-c:v','libx264','-threads','1','-c:a','copy',p/'different.mp4')
    cls.a=extract(p/'ref.mp4',18)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_quality(self):
    r=align(self.a,extract(self.p/'low.mp4',18));self.assertIsNotNone(r);self.assertEqual(r.offset,0)
 def test_offset(self):
    r=align(self.a,extract(self.p/'offset.mp4',18));self.assertIsNotNone(r);self.assertEqual(r.offset,2)
 def test_dub(self):self.assertIsNone(align(self.a,extract(self.p/'dub.mp4',18)))
 def test_different(self):self.assertIsNone(align(self.a,extract(self.p/'different.mp4',18)))
 def test_gate(self):
    a=align(self.a,extract(self.p/'low.mp4',18)); kw=dict(alignment=a,fine_sync_ms=20,decoded_ready=True,buffered_seconds=4,same_audio_verified=True,timeline_verified=True,position_error_ms=15)
    self.assertTrue(switch_allowed(**kw));self.assertFalse(switch_allowed(**{**kw,'buffered_seconds':1}));self.assertFalse(switch_allowed(**{**kw,'fine_sync_ms':100}));self.assertFalse(switch_allowed(**{**kw,'same_audio_verified':False}))
if __name__=='__main__':unittest.main()
