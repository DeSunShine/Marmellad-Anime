"""One-shot native preload configuration for the temporary Seanime server.
Run as the Seanime service user in ExecStartPre, not while Seanime is running.
The caller supplies the already isolated, preallocated cache mount.
"""
import argparse,json,os,pathlib,sqlite3
MIB=1024**2
def apply(base,check=False):
    base=pathlib.Path(base)
    marker=base/'enable-native-preload.pending'
    if not marker.is_file():return 'No pending change'
    cache=base/'stream-cache'
    if not os.path.ismount(cache):raise RuntimeError('Cache mount missing')
    stats=os.statvfs(cache);root=os.statvfs('/')
    if root.f_bavail*root.f_frsize<512*MIB:raise RuntimeError('System disk reserve too small')
    if stats.f_blocks*stats.f_frsize<1720*MIB:raise RuntimeError('Cache smaller than two bounded episodes')
    db=base/'seanime.db'
    with sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True) as c:
        row=c.execute('select value from auto_select_profiles').fetchall()
        if len(row)!=1:raise RuntimeError('Expected exactly one profile')
        profile=json.loads(row[0][0])
        if profile.get('maxSize')!='850 MB' or profile.get('batchPreference') not in ('never','avoid'):
            raise RuntimeError('Unexpected profile; inspect before enabling preload')
        s=c.execute('select enabled,download_dir,add_to_library from torrentstream_settings where id=1').fetchone()
        if not s or s!=(1,str(cache),0):raise RuntimeError('Unexpected stream settings')
    if check:return 'Preflight passed; not applied'
    backup=base/'seanime.before-native-preload.db'
    if backup.exists():raise RuntimeError('Backup already exists; inspect before proceeding')
    old_umask=os.umask(0o077)
    try:
        with sqlite3.connect(db) as c,sqlite3.connect(backup) as b:c.backup(b)
        with sqlite3.connect(db) as c:
            c.execute('update torrentstream_settings set preload_next_stream=1 where id=1')
            if c.execute('pragma integrity_check').fetchone()[0]!='ok':raise RuntimeError('DB integrity check failed')
        marker.unlink()
    finally:os.umask(old_umask)
    return 'Native next-episode preloading enabled'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('--check',action='store_true');a=p.parse_args();print(apply(a.base,a.check))
