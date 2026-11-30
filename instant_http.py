"""Range reader for explicitly authorized HTTP representations.
No automatic redirects, source discovery, or public proxy. Call only with
operator-approved URLs, never arbitrary client input. The verified reader
checks every returned chunk against the trusted digest manifest.
"""
import urllib.request, urllib.parse

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

class HTTPRangeSource:
    def __init__(self,url,size,timeout=3):
        p=urllib.parse.urlsplit(url)
        if p.username or p.password or p.fragment or not p.hostname:
            raise ValueError("Invalid source URL")
        if p.scheme!="https" and not (p.scheme=="http" and p.hostname in ("127.0.0.1","::1","localhost")):
            raise ValueError("HTTPS required outside local tests")
        if not 0<timeout<=10 or size<=0:raise ValueError("Invalid timeout or size")
        self.url=url;self.size=size;self.timeout=timeout
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def __call__(self,offset,length):
        if offset<0 or length<=0 or length>1024*1024 or offset+length>self.size:
            raise ValueError("Invalid source range")
        last=offset+length-1
        req=urllib.request.Request(self.url,headers={"Range":f"bytes={offset}-{last}","Accept-Encoding":"identity"})
        with self.opener.open(req,timeout=self.timeout) as res:
            if res.status!=206 or res.headers.get("Content-Range")!=f"bytes {offset}-{last}/{self.size}":
                raise IOError("Unexpected range response")
            if res.headers.get("Content-Encoding","identity").lower()!="identity":
                raise IOError("Unexpected content encoding")
            data=res.read(length+1)
            if len(data)!=length:raise IOError("Short or oversized response")
            return data
