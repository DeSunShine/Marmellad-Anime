"""On-demand title enrichment for a single anime; no bulk scraping or persistent AniList database."""
import json
import sys
import urllib.request
import unicodedata

SHIKI='https://shikimori.io/api/graphql'
ANILIST='https://graphql.anilist.co'

def post(endpoint, query, variables=None):
    req=urllib.request.Request(endpoint,data=json.dumps({'query':query,'variables':variables or {}}).encode(),
        headers={'User-Agent':'Marmellad-Anime/0.3 (personal metadata lookup)','Content-Type':'application/json','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as res:
        result=json.load(res)
    if result.get('errors'):
        raise ValueError('GraphQL API returned errors: '+str(result['errors']))
    return result['data']

def clean(value):
    return value.strip() if isinstance(value,str) and value.strip() else None

def norm(value):
    return unicodedata.normalize('NFKC',value).casefold().replace('ё','е')

def aliases(*values):
    out=[]; seen=set()
    for value in values:
        value=clean(value)
        if value and norm(value) not in seen:
            out.append(value);seen.add(norm(value))
    return out

def merge(media, shiki=None):
    title=media.get('title') or {}
    mal=media.get('idMal')
    if shiki and (not mal or str(shiki.get('malId'))!=str(mal)):
        raise ValueError('MyAnimeList ID mismatch; refuse to merge')
    shiki=shiki or {}
    names={'ru':clean(shiki.get('russian')),
           'ja':clean(title.get('native')) or clean(shiki.get('japanese')),
           'en':clean(title.get('english')) or clean(shiki.get('english')),
           'romaji':clean(title.get('romaji')) or clean(shiki.get('name'))}
    return {'anilist_id':media.get('id'),'mal_id':mal,'titles':names,
        'display':names['ru'] or names['en'] or names['romaji'] or names['ja'],
        'aliases':aliases(*names.values(),*(media.get('synonyms') or []),*(shiki.get('synonyms') or [])),
        'sources':{'anilist':media.get('siteUrl'),'shikimori':('https://shikimori.io/animes/'+str(shiki['id'])) if shiki.get('id') else None}}

def matches(record, query):
    q=norm(query.strip())
    return bool(q) and any(q in norm(v) for v in record['aliases'])

def enrich(media, request=post):
    mal=media.get('idMal')
    if not mal:return merge(media)
    if isinstance(mal,bool) or not isinstance(mal,int) or mal<=0:raise ValueError('Invalid MAL ID')
    data=request(SHIKI,'{ animes(ids: "'+str(mal)+'", limit: 1) { id malId name russian english japanese synonyms } }')
    rows=data['animes']
    return merge(media,rows[0] if rows else None)

def lookup(mal_id, request=post):
    if isinstance(mal_id,bool) or not isinstance(mal_id,int) or mal_id<=0:raise ValueError('Invalid MAL ID')
    media=request(ANILIST,'query ($id: Int!) { Media(idMal: $id, type: ANIME) { id idMal title { romaji english native } synonyms siteUrl } }',{'id':mal_id})['Media']
    if media.get('idMal')!=mal_id:raise ValueError('AniList ID mapping mismatch')
    return enrich(media,request)

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python3 metadata.py MAL_ID')
    print(json.dumps(lookup(int(sys.argv[1])),ensure_ascii=False,indent=2))
