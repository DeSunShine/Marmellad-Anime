"""Offline prototype. Input: JSON list of manually verified, scored reviews.
No network, no scraping, no invented reviews. One vote per independent reviewer per studio/title.
"""
import json, sys, math
from collections import defaultdict
from urllib.parse import urlparse

def rank(rows, title_id, prior=7.0, prior_count=5):
    groups=defaultdict(dict)
    for r in rows:
        if str(r.get('title_id'))!=str(title_id): continue
        studio=str(r['studio']).strip(); reviewer=str(r['reviewer_id']).strip()
        score=float(r['score']); url=str(r['url'])
        if not studio or not reviewer or not math.isfinite(score) or not 0<=score<=10 or urlparse(url).scheme!='https' or not urlparse(url).netloc:
            raise ValueError('Invalid review')
        key=studio.casefold()
        if reviewer in groups[key]:
            if groups[key][reviewer][1]!=score: raise ValueError('Conflicting duplicate review')
            continue
        groups[key][reviewer]=(studio,score)
    result=[]
    for votes in groups.values():
        n=len(votes); mean=(sum(v[1] for v in votes.values())+prior*prior_count)/(n+prior_count)
        result.append({'studio':next(iter(votes.values()))[0],'score':round(mean,2),'review_count':n,'confidence':'low' if n<5 else 'medium' if n<20 else 'higher'})
    return sorted(result,key=lambda x:(-x['score'],-x['review_count'],x['studio']))
if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('Usage: python dubrank.py reviews.json TITLE_ID')
    with open(sys.argv[1],encoding='utf8') as f: rows=json.load(f)
    print(json.dumps(rank(rows,sys.argv[2]),ensure_ascii=False,indent=2))
