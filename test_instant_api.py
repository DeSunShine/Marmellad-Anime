import json,tempfile,pathlib,threading,unittest,urllib.request,urllib.error
from http.server import ThreadingHTTPServer
from instant_api import App
from test_instant_audio import Test as Fixture
class Test(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();p=pathlib.Path(self.tmp.name);f=Fixture();f.setUp()
    f.v[0]['url']='https://example.invalid/secret';f.v[0]['path']='/private/file'
    (p/'inventory.json').write_text(json.dumps(dict(videos=f.v,tracks=f.t,approvals=f.ap)))
    self.token='local-test-token-not-a-production-secret-1234'
    self.s=ThreadingHTTPServer(('127.0.0.1',0),App(p/'inventory.json',p/'prefs.db',self.token).handler())
    self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start()
    self.base='http://127.0.0.1:'+str(self.s.server_port)
 def tearDown(self):
    self.s.shutdown();self.s.server_close();self.t.join();self.tmp.cleanup()
 def req(self,path,user='u1',data=None,auth=True):
    headers={'X-Instant-User':user}
    if auth:headers['Authorization']='Bearer '+self.token
    if data is not None:headers['Content-Type']='application/json';data=json.dumps(data).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(self.base+path,data=data,headers=headers),timeout=3) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
 def test_unauthorized(self):self.assertEqual(self.req('/v1/catalog?title=a&episode=1',auth=False)[0],401)
 def test_catalog(self):
    status,d=self.req('/v1/catalog?title=a&episode=1&dub=one');self.assertEqual(status,200);self.assertEqual(len(d['qualities']),2);self.assertNotIn('secret',json.dumps(d));self.assertNotIn('/private/file',json.dumps(d))
 def test_preference_and_isolation(self):
    self.assertEqual(self.req('/v1/preference',data=dict(title='a',episode=1,dub='two'))[0],200)
    self.assertEqual(self.req('/v1/catalog?title=a&episode=1')[1]['selected_dub'],'two')
    self.assertNotEqual(self.req('/v1/catalog?title=a&episode=1',user='u2')[1]['selected_dub'],'two')
 def test_no_fake_tracks(self):self.assertEqual(self.req('/v1/catalog?title=missing&episode=1')[1]['status'],'dub_unavailable')
 def test_invalid_preference(self):self.assertEqual(self.req('/v1/preference',data=dict(title='a',episode=1,dub='fake'))[0],400)
if __name__=='__main__':unittest.main()
