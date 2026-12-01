"""Per-user dubbing preferences, local SQLite storage, and playback planning.
Caller must provide a user ID derived from authenticated session, never a request parameter.
This module is not a public endpoint.
"""
import sqlite3
from instant_audio import select_dub,quality_options,audio_change
class Preferences:
    def __init__(self,path):
        self.path=path
        with sqlite3.connect(path) as c:
            c.execute('CREATE TABLE IF NOT EXISTS dub_preferences(user_id TEXT NOT NULL,title_id TEXT NOT NULL,dub_id TEXT NOT NULL, PRIMARY KEY(user_id,title_id))')
    @staticmethod
    def validate(*values):
        if any(not isinstance(x,str) or not x.strip() or len(x)>256 for x in values):raise ValueError('Invalid preference identity')
    def get(self,user_id,title_id):
        self.validate(user_id,title_id)
        with sqlite3.connect(self.path) as c:
            r=c.execute('SELECT dub_id FROM dub_preferences WHERE user_id=? AND title_id=?',(user_id,title_id)).fetchone()
            return r[0] if r else None
    def save(self,user_id,cat,dub_id):
        title=cat['title_id'];self.validate(user_id,title,dub_id)
        if not any(d['dub_id']==dub_id for d in cat['dubs']):raise ValueError('Unavailable dubbing edition')
        with sqlite3.connect(self.path) as c:
            c.execute('INSERT INTO dub_preferences VALUES(?,?,?) ON CONFLICT(user_id,title_id) DO UPDATE SET dub_id=excluded.dub_id',(user_id,title,dub_id))
    def clear(self,user_id,title_id):
        self.validate(user_id,title_id)
        with sqlite3.connect(self.path) as c:c.execute('DELETE FROM dub_preferences WHERE user_id=? AND title_id=?',(user_id,title_id))

def build_plan(cat,videos,preferences,user_id,reviews=(),requested_id=None):
    preferred=preferences.get(user_id,cat['title_id'])
    selected=select_dub(cat,reviews,preferred,requested_id)
    if not selected:return {'status':'dub_unavailable','dubs':cat['dubs'],'unresolved':cat['unresolved']}
    return {'status':'ready_for_selection','selected_dub':selected['dub_id'],'dubs':cat['dubs'],'qualities':quality_options(cat,selected['dub_id'],videos),'unresolved':cat['unresolved'],'preference_unavailable':bool(preferred and preferred!=selected['dub_id'] and requested_id is None)}
