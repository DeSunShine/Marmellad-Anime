import unittest
from instant_audio import catalog,select_dub,quality_options,audio_change
class Test(unittest.TestCase):
 def setUp(self):
    v=dict(authorized=True,playable=True,title_id='a',episode=1)
    self.v=[dict(v,id='web'),dict(v,id='bd')]
    t=dict(authorized=True,title_id='a',episode=1,identity_verified=True,language='rus',kind='embedded')
    self.t=[dict(t,id='t1',dub_id='one',studio='Studio A',video_id='web'),dict(t,id='t2',dub_id='two',studio='Studio B',video_id='bd'),dict(t,id='t3',dub_id='one-other',studio='Studio A',video_id='bd'),dict(t,id='t4',dub_id='three',studio='Studio C',kind='external'),dict(t,id='t5',dub_id='unknown',studio='Studio D',identity_verified=False),dict(t,id='t6',dub_id='jp',studio='Original',language='jpn',video_id='bd'),dict(t,id='bad',dub_id='bad',studio='Bad',authorized=False)]
    self.ap=[dict(video_id='bd',track_id='t1',timeline_verified=True,audio_identity_verified=True,offset_ms=125,residual_ms=10)]
    self.c=catalog('a',1,self.v,self.t,self.ap)
 def test_distinct_editions(self):self.assertEqual({d['dub_id'] for d in self.c['dubs']},{'one','one-other','two','jp'})
 def test_unresolved(self):self.assertEqual({t['track_id'] for t in self.c['unresolved']},{'t4','t5'})
 def test_preference(self):self.assertEqual(select_dub(self.c,preferred_id='two')['dub_id'],'two')
 def test_missing_manual(self):self.assertIsNone(select_dub(self.c,requested_id='three'))
 def test_no_silent_japanese(self):self.assertIsNone(select_dub(dict(self.c,dubs=[d for d in self.c['dubs'] if d['language']=='ja'])))
 def test_quality_independent(self):self.assertEqual({v['id'] for v in quality_options(self.c,'one',self.v)},{'web','bd'})
 def test_switch_same_position(self):
    r=audio_change(self.c,'bd','one',10,20);self.assertEqual(r['video_position'],10);self.assertEqual(r['audio_position'],10.125)
 def test_no_silent_video_change(self):self.assertEqual(audio_change(self.c,'web','two',10,20)['status'],'incompatible_video')
 def test_bad_sync(self):self.assertEqual(len(quality_options(catalog('a',1,self.v,self.t,[dict(self.ap[0],residual_ms=99)]),'one',self.v)),1)
 def test_review(self):
    rows=[dict(title_id='a',studio='Studio B',reviewer_id=str(i),score=9,url='https://example.org/review') for i in range(10)]
    self.assertEqual(select_dub(self.c,rows)['dub_id'],'two')
if __name__=='__main__':unittest.main()
