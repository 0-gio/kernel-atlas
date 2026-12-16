"""Record intermediate trees while replaying the GL-MT1300 publication."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import openwrt_source


def replay(work, repo):
    key = '4825d20bf021'
    record = json.loads(Path('releases', key+'.json').read_text())
    archive = work/(key+'.arc')
    if openwrt_source.digest(archive) != record['sha256']:
        raise ValueError('SDK checksum')
    stages = {}
    with tempfile.TemporaryDirectory() as tmp:
        def checkpoint(root, label):
            def git(*args):
                return subprocess.check_output(['git', '--git-dir='+str(repo),
                    '--work-tree='+str(root), *args], cwd=root,
                    env=dict(os.environ, GIT_INDEX_FILE=tmp+'/index')).decode().strip()
            git('add','--force','--all','--','.')
            stages[label] = git('write-tree')
            return stages[label]
        result = openwrt_source.build(record, archive, work, checkpoint)
    if result['patches'] != record['patches'] or result['configs'] != record['configs']:
        raise ValueError('patch order or profile changed')
    if stages['ramips patches'] != record['components'][0]['tree']:
        raise ValueError('final tree differs')
    Path('history/openwrt.json').write_text(json.dumps(stages, indent=2)+'\n')


if __name__ == '__main__':
    replay(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
