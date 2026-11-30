"""On-demand Shikimori public metadata and discussion references.
No automatic sentiment score; only explicitly mentioned known studios.
No user identifiers or comment text are stored or returned.
"""
import json, re, sys, urllib.request, urllib.parse
from metadata import norm

BASE='https://shikimori.io/api/'
def get(path, params=None):
    u=BASE+path+('?' + urllib.parse.urlencode(params) if params else '')
    req=urllib.request.Request(u,headers={'User-Agent':'Marmellad-Anime/0.4 (personal metadata lookup)','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as r:return json.load(r)

def mentions(studios, comments, topic):
    out=[]; seen=set()
    for c in comments:
        if c.get('is_offtopic') or c.get('commentable_type')!='Topic' or str(c.get('commentable_id'))!=str(topic):continue
        body=norm(str(c.get('body','')))
        for studio in studios:
            if re.search(r'(?<!\w)'+re.escape(norm(studio))+r'(?!\w)',body):
                cid=c.get('id')
                if isinstance(cid,int) and (studio,cid) not in seen:
                    seen.add((studio,cid));out.append({'studio':studio,'url':'https://shikimori.io/comments/'+str(cid),'status':'unreviewed_mention'})
    return out

def lookup(mal, request=get):
    if isinstance(mal,bool) or not isinstance(mal,int) or mal<=0:raise ValueError('invalid MAL ID')
    data=request('animes/'+str(mal))
    if str(data.get('myanimelist_id') or data.get('id'))!=str(mal):raise ValueError('MAL ID mismatch')
    studios=list(dict.fromkeys(s.strip() for s in data.get('fandubbers',[]) if isinstance(s,str) and s.strip()))
    topic=data.get('topic_id')
    comments=request('comments',{'commentable_id':topic,'commentable_type':'Topic','limit':20,'page':1}) if topic else []
    return {'mal_id':mal,'known_studios':studios,'comments_examined':len(comments),'discussion_references':mentions(studios,comments,topic),'note':'Mentions are not ratings; studio list does not establish audio availability.'}
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python3 discussion.py MAL_ID')
    print(json.dumps(lookup(int(sys.argv[1])),ensure_ascii=False,indent=2))
