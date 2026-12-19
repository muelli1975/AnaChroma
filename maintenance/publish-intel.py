"""Add the Intel archive from a successful native run to its existing release."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import urllib.request

plan=json.loads(Path('maintenance/intel-release.json').read_text())
repo=plan['repo']
tag=plan['tag']
root=Path('artifacts')
assert os.environ['GITHUB_REPOSITORY']==repo
def api(endpoint,method='GET',**values):
    cmd=['gh','api','--method',method,'repos/'+repo+endpoint]
    for k,v in values.items():cmd+=['-f',k+'='+v]
    raw=subprocess.check_output(cmd)
    return json.loads(raw) if raw else None

def filehash(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def download_hash(asset):
    with urllib.request.urlopen(asset['browser_download_url']+'?verify='+str(asset['id']),timeout=240) as f:return hashlib.file_digest(f,'sha256').hexdigest()
def release():return api('/releases/tags/'+tag)
def assets(r):return {a['name']:a for a in r['assets']}
def rename(asset,name):api('/releases/assets/'+str(asset['id']),'PATCH',name=name)
def remove(asset):api('/releases/assets/'+str(asset['id']),'DELETE')

r=release();old=assets(r)
assert r['id']==plan['release_id'] and not r['draft'] and not r['immutable']
assert {k:[a['id'],a['digest']] for k,a in old.items()}==plan['assets']
oldbody=r['body']; assert (oldbody.rstrip()==plan['notes'].rstrip() or hashlib.sha256(oldbody.encode()).hexdigest()==plan['old_body_hash'])
run=api('/actions/runs/'+str(plan['run']));assert run['head_sha']==plan['commit'] and run['conclusion']=='success'
subprocess.run(['gh','run','download',str(plan['run']),'--repo',repo,'--name',plan['artifact'],'--dir',str(root)],check=True)
archive=root/plan['archive'];digest=filehash(archive);assert archive.stat().st_size>1000000
checksum=plan['checksum'];manifest=root/checksum
if checksum=='SHA256SUMS.txt':
    listed={k:v['digest'][7:] for k,v in old.items() if k.endswith(('.zip','.tar.gz'))}
    listed[archive.name]=digest
    manifest.write_text(''.join(f'{v}  {k}\n' for k,v in sorted(listed.items())),encoding='ascii')
else:
    assert manifest.read_text().split()==[digest,archive.name]
ready={};renamed={};backup=None;published=False
try:
    for f in (archive,manifest):
        tmp=f.with_name(f.name+'.staging-'+str(plan['run']))
        tmp.hardlink_to(f)
        subprocess.run(['gh','release','upload',tag,str(tmp),'--repo',repo],check=True)
        a=assets(release())[tmp.name];ready[f.name]=a
        assert a['size']==f.stat().st_size and a['digest']=='sha256:'+filehash(f)
        assert download_hash(a)==filehash(f)
    current=release()
    assert current['body']==oldbody and {k:a['id'] for k,a in assets(current).items() if k in old}=={k:a['id'] for k,a in old.items()}
    for name,a in ready.items():
        if name in old:
            assert name=='SHA256SUMS.txt'
            rename(old[name],name+'.previous-'+str(plan['run']));backup=old[name]
        rename(a,name);renamed[name]=a
    api('/releases/'+str(r['id']),'PATCH',body=plan['notes']);published=True
    final=release();items=assets(final)
    assert final['body']==plan['notes'] and final['target_commitish']==r['target_commitish']
    for k,a in old.items():
        if not (backup and k==checksum):assert items[k]['id']==a['id'] and items[k]['digest']==a['digest']
    for k in (archive.name,checksum):
        assert download_hash(items[k])==filehash(root/k)
    if backup:remove(backup)
except BaseException:
    if published:api('/releases/'+str(r['id']),'PATCH',body=oldbody)
    for k,a in renamed.items():rename(a,a['name'])
    if backup:rename(backup,checksum)
    for a in ready.values():remove(a)
    raise
print('Verified public Intel download:',archive.name,digest,flush=True)
