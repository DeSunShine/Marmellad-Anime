import unittest,tempfile,pathlib
from instant_preferences import Preferences,build_plan
from test_instant_audio import Test as Fixture
class Test(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.p=Preferences(pathlib.Path(self.tmp.name)/'prefs.db')
    f=Fixture();f.setUp();self.c=f.c;self.v=f.v
 def tearDown(self):self.tmp.cleanup()
 def test_isolated(self):
    self.p.save('u1',self.c,'two');self.assertEqual(self.p.get('u1','a'),'two');self.assertIsNone(self.p.get('u2','a'))
 def test_manual_not_silently_saved(self):
    self.p.save('u',self.c,'two');r=build_plan(self.c,self.v,self.p,'u',requested_id='one');self.assertEqual(r['selected_dub'],'one');self.assertEqual(self.p.get('u','a'),'two')
 def test_preserve_across_restart(self):
    self.p.save('u',self.c,'one');p=Preferences(self.p.path);r=build_plan(self.c,self.v,p,'u');self.assertEqual(r['selected_dub'],'one');self.assertEqual(len(r['qualities']),2)
 def test_clear(self):
    self.p.save('u',self.c,'one');self.p.clear('u','a');self.assertIsNone(self.p.get('u','a'))
 def test_reject_unknown(self):
    with self.assertRaises(ValueError):self.p.save('u',self.c,'nonexistent')
 def test_explicit_missing(self):self.assertEqual(build_plan(self.c,self.v,self.p,'u',requested_id='nonexistent')['status'],'dub_unavailable')
if __name__=='__main__':unittest.main()
