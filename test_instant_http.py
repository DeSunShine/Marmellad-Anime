import unittest, threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from instant_engine import manifest_from_bytes,VerifiedReader
from instant_http import HTTPRangeSource
DATA=bytes(range(256))*64

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        if self.path=='/redirect':
            self.send_response(302);self.send_header('Location','/valid');self.end_headers();return
        if self.path=='/full':
            self.send_response(200);self.end_headers();return
        a,b=map(int,self.headers['Range'].split('=')[1].split('-'))
        self.send_response(206)
        self.send_header('Content-Range',f'bytes {a}-{b}/{len(DATA)}')
        self.end_headers()
        self.wfile.write(DATA[a:b+1] if self.path=='/valid' else b'x'*(b-a+1))

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.t=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.t.start()
        cls.base=f'http://127.0.0.1:{cls.s.server_port}'
    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown();cls.s.server_close();cls.t.join()
    def source(self,path):return HTTPRangeSource(self.base+path,len(DATA))
    def test_exact_handoff(self):
        rep=manifest_from_bytes(DATA,'test',1,'cut','audio',1024)
        r=VerifiedReader(rep,[self.source('/valid')],budget=4096)
        self.assertEqual(r.prepare(4096),4096)
        part=r.read(0,2000)
        calls=[]
        def local(o,n):calls.append(o);return DATA[o:o+n]
        r.prefer_sources([local,self.source('/valid')])
        self.assertEqual(part+r.read(2000,4096),DATA[:6096])
        self.assertTrue(calls)
    def test_http_mismatch_fallback(self):
        rep=manifest_from_bytes(DATA,'test',1,'cut','audio',1024)
        r=VerifiedReader(rep,[self.source('/wrong'),self.source('/valid')])
        self.assertEqual(r.read(0,2048),DATA[:2048])
        self.assertEqual(r.stats['source_failures'],2)
    def test_reject_full_response(self):
        with self.assertRaises(IOError):self.source('/full')(0,1024)
    def test_reject_redirect(self):
        with self.assertRaises(IOError):self.source('/redirect')(0,1024)
if __name__=='__main__':unittest.main()
