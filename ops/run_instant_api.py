"""Start isolated Instant API using systemd's private StateDirectory."""
import os,pathlib,secrets
from http.server import ThreadingHTTPServer
from instant_api import App
def main():
    os.umask(0o077)
    state=pathlib.Path(os.environ['STATE_DIRECTORY'])
    tokenfile=state/'service-token'
    try:
        fd=os.open(tokenfile,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    except FileExistsError:pass
    else:
        with os.fdopen(fd,'w') as f:f.write(secrets.token_urlsafe(48))
    token=tokenfile.read_text().strip()
    app=App('/opt/marmellad-instant/inventory.json',state/'preferences.db',token)
    with ThreadingHTTPServer(('127.0.0.1',43212),app.handler()) as s:s.serve_forever()
if __name__=='__main__':main()
