import unittest
import numpy as np
from instant_sync import refine_audio,RATE
class Test(unittest.TestCase):
 def setUp(self):self.a=np.random.default_rng(42).normal(0,.1,RATE*12)
 def test_fractional_offset(self):
    b=np.r_[np.zeros(1000),self.a];r=refine_audio(self.a,b,0)
    self.assertIsNotNone(r);self.assertAlmostEqual(r.offset_ms,125,places=1);self.assertLess(r.drift_ms,1)
 def test_drift(self):
    b=np.interp(np.arange(len(self.a))*1.005,np.arange(len(self.a)),self.a);self.assertIsNone(refine_audio(self.a,b,0))
 def test_different_audio(self):self.assertIsNone(refine_audio(self.a,np.random.default_rng(5).normal(0,.1,len(self.a)),0))
 def test_silence(self):self.assertIsNone(refine_audio(np.zeros_like(self.a),np.zeros_like(self.a),0))
if __name__=='__main__':unittest.main()
