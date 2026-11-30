"""Bounded on-demand search against Shikimori's public anime search API."""
import json, sys
from discussion import get

def search(query, request=get):
    query=query.strip()
    if not 2<=len(query)<=100:raise ValueError('Query must have 2–100 characters')
    rows=request('animes',{'search':query,'limit':10,'page':1})
    return [{'mal_id':r['id'],'ru':r.get('russian') or None,'name':r.get('name') or None,'year':(r.get('aired_on') or '')[:4] or None,'source':'https://shikimori.io/animes/'+str(r['id'])} for r in rows if isinstance(r.get('id'),int)]

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python3 search_titles.py QUERY')
    print(json.dumps(search(sys.argv[1]),ensure_ascii=False,indent=2))
