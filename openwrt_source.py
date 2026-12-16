"""Reconstruct the MT7621 target from vendor SDK overlays and Linux releases."""
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import libarchive
import extract as ex
from routers import inventory

bases={
 '4.14.241':'b5bb04bb70154ba27a08bc1c067eb7c08fc3d513da58e6a33d6645b3a1889f7d',
 '3.10.108':'3849ea8119517f605f9d53c57dd6c539af8d584c2f1d9031f4f56283af3409a5'}
targets={'4825d20bf021':'4.14.241'}

def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def build(row,archive,work,checkpoint=None):
    version=targets[ex.key(row)]
    suffix='4.14' if version.startswith('4.') else version
    base=work/f'linux-{version}.tar.xz'
    if digest(base)!=bases[version]:raise ValueError('Linux checksum')
    root=work/('linux-'+version)
    if not root.is_dir():
        subprocess.run(['tar','-xJf',base,'-C',work],check=True)
    # Copy the two file overlays before applying generic and target patches.
    with tempfile.TemporaryDirectory() as d:
        dest=Path(d)/'kernel'
        subprocess.run(['cp','-a',root,dest],check=True)
        if checkpoint: checkpoint(dest,'base')
        inputs={}
        with libarchive.file_reader(str(archive)) as entries:
            for e in entries:
                if not e.isreg:continue
                match=re.search(r'(?:^|/)target/linux/((?:generic|ramips)/.+)$',e.pathname)
                if not match:continue
                key=match[1]
                if '..' in key.split('/') or '.git' in key.split('/'):raise ValueError(key)
                if key.startswith(('ramips/','generic/')):
                    inputs[key]=(b''.join(e.get_blocks()),e.mode&0o777)
        config={}
        layers=[]
        for platform in ['generic','ramips']:
            for name in ['files','files-'+suffix]:
                prefix=platform+'/'+name+'/'
                for k,(data,mode) in inputs.items():
                    if not k.startswith(prefix):continue
                    p=dest/k[len(prefix):]
                    if not p.resolve().is_relative_to(dest) or p.is_symlink():raise ValueError(p)
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_bytes(data);p.chmod(mode)
            if checkpoint: checkpoint(dest,platform+' files')
        patches=[]
        for platform in ['generic','ramips']:
            for name in ['backport','pending','hack','patches']:
                prefix=f'{platform}/{name}-{suffix}/'
                for k in sorted(inputs):
                    if not k.startswith(prefix) or not k.endswith('.patch'):continue
                    subprocess.run(['patch','-s','-p1','-f','--no-backup-if-mismatch'],cwd=dest,input=inputs[k][0],check=True)
                    patches.append(k)
            if checkpoint: checkpoint_tree=checkpoint(dest,platform+' patches')
        if not patches:raise ValueError('no patches')
        for layer in ['generic','ramips','ramips/mt7621']:
            for name in ['config-'+suffix,'config-default']:
                k=layer+'/'+name
                if k not in inputs:continue
                layers.append(k)
                for line in inputs[k][0].decode('latin1').splitlines():
                    m=re.match(r'(?:# )?(CONFIG_\w+)(?:=| is not set)',line)
                    if m:config[m[1]]=line
                break
        if not layers[-1].startswith('ramips/mt7621/'):raise ValueError(layers)
        config['CONFIG_MIPS']='CONFIG_MIPS=y'
        cfg=('\n'.join(config.values())+'\n').encode()
        h=hashlib.sha256(cfg).hexdigest()
        (work/h).write_bytes(cfg)
        files={}
        for p in dest.rglob('*'):
            rel=p.relative_to(dest).as_posix()
            if p.is_symlink():files[rel]=('120000',os.fsencode(os.readlink(p)))
            elif p.is_file():files[rel]=('100755' if p.stat().st_mode&0o100 else '100644',p.read_bytes())
        c=dict(project='linux',tree=checkpoint_tree if checkpoint else ex.store_tree('linux',files),version=version,
               path='target/linux/ramips + generic',profile='mt7621',config=h)
        return dict(row,bytes=str(archive.stat().st_size),sha256=digest(archive),components=[c],
                    configs={'mt7621/linux.config':h},layers=layers,patches=patches,
                    base_url=f'https://cdn.kernel.org/pub/linux/kernel/v{version[0]}.x/{base.name}',
                    base_sha256=bases[version])

if __name__=='__main__':
    archive=Path(sys.argv[1]).resolve()
    print(json.dumps(build(inventory()[archive.stem],archive,archive.parent),indent=2))
