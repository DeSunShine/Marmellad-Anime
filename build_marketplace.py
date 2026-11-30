"""Validate explicitly approved upstream marketplace entries and build a static index."""
import json, pathlib, urllib.request
ROOT=pathlib.Path(__file__).resolve().parent
UPSTREAM='https://raw.githubusercontent.com/5rahim/seanime-extensions/main/marketplace.json'
IDS={'alternative-titles','shikimorisync'}
def build(items):
    selected=[i for i in items if i.get('id') in IDS]
    if {i['id'] for i in selected}!=IDS or len(selected)!=len(IDS):
        raise ValueError('Approved upstream entries missing or duplicated')
    for i in selected:
        if i.get('type')!='plugin' or not i['manifestURI'].startswith('https://raw.githubusercontent.com/nnotwen/n-seanime-extensions/'):
            raise ValueError('Unexpected upstream manifest: review before updating')
    return sorted(selected,key=lambda i:i['id'])
if __name__=='__main__':
    with urllib.request.urlopen(UPSTREAM,timeout=20) as r: items=json.load(r)
    (ROOT/'marketplace.json').write_text(json.dumps(build(items),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
