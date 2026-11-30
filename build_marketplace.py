"""Build the shared catalog from a curated, explicit list. No automatic execution of third-party code."""
import json, pathlib, urllib.request
ROOT=pathlib.Path(__file__).resolve().parent
UPSTREAM='https://raw.githubusercontent.com/Bas1874/Seanime-Marketplace/refs/heads/main/Marketplace/Main.json'
APPROVED=json.loads("{\"AniLiberty\":[\"anime-torrent-provider\",\"https://raw.githubusercontent.com/vsecoder/AniLiberty-Seanime/main/src/manifest.json\"],\"animetosho-new\":[\"anime-torrent-provider\",\"https://raw.githubusercontent.com/faddix/seanime-animetosho-new/main/animetosho-new.json\"],\"torrentclaw\":[\"anime-torrent-provider\",\"https://raw.githubusercontent.com/Jhoorodre/seanime-provider/refs/heads/master/src/torrentclaw/torrentclaw-provider.json\"],\"archive-org\":[\"anime-torrent-provider\",\"https://raw.githubusercontent.com/Lampe332/seanime-archive-org/main/manifest.json\"],\"anistar\":[\"onlinestream-provider\",\"https://raw.githubusercontent.com/Lampe332/seanime-anistar/main/manifest.json\"],\"alternative-titles\":[\"plugin\",\"https://raw.githubusercontent.com/nnotwen/n-seanime-extensions/master/plugins/Alternative%20Titles/alternative-titles.json\"],\"shikimorisync\":[\"plugin\",\"https://raw.githubusercontent.com/nnotwen/n-seanime-extensions/master/plugins/ShikimoriSync/shikimorisync.json\"]}")
FIELDS=('id','name','description','author','manifestURI','icon','type','language','lang','website','version')
def build(items):
    selected=[i for i in items if i.get('id') in APPROVED]
    if {i['id'] for i in selected}!=set(APPROVED) or len(selected)!=len(APPROVED):
        raise ValueError('Approved entries missing or duplicated')
    for i in selected:
        if [i.get('type'),i.get('manifestURI')]!=APPROVED[i['id']]:
            raise ValueError('Unexpected upstream manifest: review before updating')
        if i.get('brokenTag') or i.get('deprecatedTag'):
            raise ValueError('Upstream marks extension as broken/deprecated')
    return [{k:i[k] for k in FIELDS if k in i} for i in selected]
if __name__=='__main__':
    with urllib.request.urlopen(UPSTREAM,timeout=20) as r: items=json.load(r)
    selected=build(items)
    own=json.loads((ROOT/'extensions/titles/manifest.json').read_text(encoding='utf8'))
    selected.append({k:own[k] for k in FIELDS if k in own})
    for i in selected:
        with urllib.request.urlopen(i['manifestURI'],timeout=20) as r: manifest=json.load(r)
        if any(manifest.get(k)!=i.get(k) for k in ('id','type','version')):
            raise ValueError('Manifest mismatch: '+i['id'])
    (ROOT/'marketplace.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
