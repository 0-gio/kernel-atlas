"""Look up whole-tree identities. A matching tree proves content only."""
import json
from pathlib import Path
import subprocess
from preserve import PROJECTS, git


def match(project):
    repo = '../inputs/'+('stable' if project == 'linux' else project)+'.git'
    trees = {c['tree'] for path in Path('releases').glob('*.json')
             for c in json.loads(path.read_text())['components'] if c['project']==project}
    matches = {}
    with subprocess.Popen(['git','-C',repo,'log','--all','--format=%T %H'],
                          stdout=subprocess.PIPE, text=True) as proc:
        for line in proc.stdout:
            tree, commit = line.split()
            if tree in trees:
                matches.setdefault(tree, []).append(commit)
    if proc.wait(): raise RuntimeError(repo)
    Path('history',project+'.json').write_text(json.dumps(matches,sort_keys=True,indent=2)+'\n')
    print(project,len(trees),len(matches), 'ambiguous',sum(len(v)>1 for v in matches.values()))


if __name__ == '__main__':
    import sys
    for p in sys.argv[1:] or PROJECTS:
        match(p)
