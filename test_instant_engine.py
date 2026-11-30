import unittest
from instant_engine import manifest_from_bytes,VerifiedReader,preload_allowed
class Tests(unittest.TestCase):
    def setUp(self):
        self.data=bytes(range(256))*64
        self.rep=manifest_from_bytes(self.data,'fixture',1,'cut','audio',1024)
        self.good=lambda offset,n:self.data[offset:offset+n]
    def test_exact_cross_chunk_range(self):
        r=VerifiedReader(self.rep,[self.good])
        self.assertEqual(r.read(1000,3000),self.data[1000:4000])
    def test_fallback_mismatch(self):
        r=VerifiedReader(self.rep,[lambda o,n:b'x'*n,self.good])
        self.assertEqual(r.read(500,2000),self.data[500:2500])
        self.assertGreater(r.stats['source_failures'],0)
    def test_switch_mid_read(self):
        def source(o,n):
            if o>=1024:raise TimeoutError()
            return self.good(o,n)
        r=VerifiedReader(self.rep,[source,self.good])
        self.assertEqual(r.read(0,4096),self.data[:4096])
    def test_fail_closed(self):
        r=VerifiedReader(self.rep,[lambda o,n:b'x'*n])
        with self.assertRaises(IOError):r.read(0,1)
    def test_prefix_and_tail(self):
        r=VerifiedReader(self.rep,[self.good],budget=4096)
        self.assertEqual(r.prepare(4096),4096)
        self.assertIn(0,r.cache);self.assertIn(15,r.cache)
        self.assertEqual(r.read(0,100),self.data[:100])
        self.assertEqual(r.stats['cache_hits'],1)
    def test_cache_bounded(self):
        r=VerifiedReader(self.rep,[self.good],budget=2048)
        r.read(0,8192);self.assertLessEqual(r.used,2048)
    def test_invalid_range(self):
        r=VerifiedReader(self.rep,[self.good])
        with self.assertRaises(ValueError):r.read(-1,1)
        with self.assertRaises(ValueError):r.read(0,len(self.data)+1)
    def test_admission(self):
        m=1024**2
        self.assertTrue(preload_allowed(400*m,400*m,958*m,1200*m,400*m))
        self.assertFalse(preload_allowed(406*m,850*m,958*m,1200*m,850*m))
        self.assertFalse(preload_allowed(400*m,400*m,958*m,600*m,400*m))
        self.assertFalse(preload_allowed(400*m,0,958*m,1200*m,0))
if __name__=='__main__':unittest.main()
