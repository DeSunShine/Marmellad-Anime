"""Loopback-only Instant catalog API for an authenticated reverse proxy/client adapter.

Reads an operator-maintained inventory of authorized media. Does not discover media
or expose source URLs/file paths. Authentication uses a separate random service token;
user identity is supplied by the trusted authenticated adapter, never a public client.
Do not expose this port to the internet.
"""
import argparse, hmac, json, os, pathlib, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from instant_audio import catalog
from instant_preferences import Preferences, build_plan
MAX_BODY=16384
MAX_INVENTORY=4*1024*1024
ID=re.compile(r'^[A-Za-z0-9._:-]{1,128}$')

class App:
    def __init__(self, inventory, prefs, token):
        if not isinstance(token,str) or len(token)<32:raise ValueError('Service token too short')
        self.inventory=pathlib.Path(inventory)
        self.prefs=Preferences(prefs)
        self.token=token
    def load(self,title,episode):
        if not ID.fullmatch(title) or not 1<=episode<=100000:raise ValueError('Invalid media identity')
        with self.inventory.open('rb') as f:raw=f.read(MAX_INVENTORY+1)
        if len(raw)>MAX_INVENTORY:raise ValueError('Inventory too large')
        d=json.loads(raw)
        c=catalog(title,episode,d.get('videos',[]),d.get('tracks',[]),d.get('approvals',[]))
        # Never return URLs, paths or internal credentials to clients.
        fields=('id','title_id','episode','authorized','playable','height','native_height','source','bitrate_mbps','codec','hdr','bit_depth','source_verified')
        videos=[{k:v[k] for k in fields if k in v} for v in d.get('videos',[]) if v.get('title_id')==title and v.get('episode')==episode]
        return c,videos,d.get('reviews',[])
    def plan(self,user,title,episode,dub=None):
        c,v,r=self.load(title,episode)
        return build_plan(c,v,self.prefs,user,r,requested_id=dub)
    def save(self,user,title,episode,dub):
        c,_,_=self.load(title,episode)
        self.prefs.save(user,c,dub)
        return {'status':'saved'}
    def handler(self):
        app=self
        class H(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def response(self,status,data):
                raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
                self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            def authenticate(self):
                supplied=self.headers.get('Authorization','')
                if not hmac.compare_digest(supplied.encode(),('Bearer '+app.token).encode()):return None
                u=self.headers.get('X-Instant-User','')
                return u if ID.fullmatch(u) else None
            def process(self,post=False):
                u=self.authenticate()
                if not u:return self.response(401,{'error':'Unauthorized'})
                try:
                    p=urlsplit(self.path)
                    if p.path=='/health' and not post:return self.response(200,{'status':'ok'})
                    if p.path=='/v1/catalog' and not post:
                        q=parse_qs(p.query,strict_parsing=True)
                        title=q['title'][0];episode=int(q['episode'][0]);dub=q.get('dub',[None])[0]
                        return self.response(200,app.plan(u,title,episode,dub))
                    if p.path=='/v1/preference' and post:
                        n=int(self.headers.get('Content-Length','0'))
                        if not 0<n<=MAX_BODY:return self.response(413,{'error':'Invalid body size'})
                        if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.response(415,{'error':'JSON required'})
                        d=json.loads(self.rfile.read(n))
                        return self.response(200,app.save(u,d['title'],int(d['episode']),d['dub']))
                    return self.response(404,{'error':'Not found'})
                except (KeyError,ValueError,TypeError):return self.response(400,{'error':'Invalid request or inventory'})
                except Exception:return self.response(503,{'error':'Catalog unavailable'})
            def do_GET(self):self.process()
            def do_POST(self):self.process(True)
        return H

def main():
    p=argparse.ArgumentParser();p.add_argument('--inventory',required=True);p.add_argument('--preferences',required=True);p.add_argument('--token-file',required=True);p.add_argument('--port',type=int,default=43212);a=p.parse_args()
    token=pathlib.Path(a.token_file).read_text().strip()
    app=App(a.inventory,a.preferences,token)
    with ThreadingHTTPServer(('127.0.0.1',a.port),app.handler()) as server:server.serve_forever()
if __name__=='__main__':main()
