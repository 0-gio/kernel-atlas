"""Recover the board config named by an early kernel_<board>_build wrapper."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tarfile
file,archive=map(Path,sys.argv[1:])
r=json.loads(file.read_text())
with archive.open('rb') as src:
    if hashlib.file_digest(src,'sha256').hexdigest()!=r['sha256']:
        raise ValueError('checksum mismatch')
with tarfile.open(archive,mode='r|*') as tar:
    for entry in tar:
        path=entry.name.removeprefix('./')
        match=re.fullmatch(r'(?:GPL/)?(?:base/)?kernel_(.+)_build/Config[.]\1',path)
        if not (match and entry.isfile() and entry.size<2000000):continue
        if not any(c['path'].startswith(path.rsplit('/',1)[0]+'/') for c in r['components']):continue
        data=tar.extractfile(entry).read()
        digest=hashlib.sha256(data).hexdigest()
        r['configs'][path]=digest
        (Path('configs')/digest).write_bytes(data)
        r['config_revision']=subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()
        file.write_text(json.dumps(r,indent=2)+'\n')
        print(path,digest)
