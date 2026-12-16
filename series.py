"""Replay BusyBox series without running vendor scripts or altering release trees."""
import os
import subprocess
import tempfile
from pathlib import Path
from preserve import git
from lineage import commit


def replay(source, package, revision):
    repo = Path('../busybox').resolve()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)/'work'
        root.mkdir()
        def run(*args, **kwargs):
            return subprocess.check_output(['git', '--git-dir='+str(repo),
                '--work-tree='+str(root), *args], cwd=root,
                env=dict(os.environ, GIT_INDEX_FILE=tmp+'/index'), **kwargs)
        run('read-tree',source)
        run('checkout-index','-a','-u')
        tip=source
        for line in git('busybox','show',package+':series').splitlines():
            name=line.strip()
            if not name or name.startswith('#'): continue
            if '/' in name or len(name.split())!=1: raise ValueError(name)
            data=run('show',package+':'+name)
            if name=='0006-avm-telnetd.patch' or name.startswith('0005-udhcpc-when-'):
                subprocess.run(['patch','-s','-p1','--batch','--forward','--fuzz=1',
                    '--no-backup-if-mismatch'],cwd=root,input=data,check=True)
                run('add','--force','--all','--','.')
            else:
                run('apply','--index','--whitespace=nowarn','-',input=data)
            tree=run('write-tree').decode().strip()
            tip=commit('busybox',tree,'AVM · '+name+'\n\nPackage: '+package,revision,tip)
        return tip
