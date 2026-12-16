"""Smoke-test publication in disposable repositories with an ephemeral signing key."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import extract
import publish


class TestPublication(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            root=base/'kernel-atlas'
            root.mkdir()
            repo=base/'linux'
            subprocess.run(['git','init','-q','--bare',repo],check=True)
            subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(base/'key')],check=True)
            def git(*args,**kwargs):
                return subprocess.check_output(['git','-C',repo,*args],**kwargs).decode().strip()
            for k,v in [('gpg.format','ssh'),('user.signingkey',str(base/'key')),
                        ('user.name','Local test'),('user.email','test@example.invalid')]:
                git('config',k,v)
            tree=git('mktree',input=b'')
            row=dict(model='Test',version='0',url='https://example.invalid/',sha256='0'*64,configs={})
            rid=extract.key(row)
            path=base/(rid+'.json')
            path.write_text(json.dumps(dict(row,components=[dict(project='linux',tree=tree,path='kernel')])))
            with patch.object(extract,'ROOT',root),patch.object(publish,'ROOT',root),patch.object(publish,'inventory',return_value={rid:row}):
                publish.publish(path,'1'*40)
                source=json.loads((root/'releases'/path.name).read_text())['components'][0]
                first=source['commit']
                self.assertEqual(git('log','-1','--format=%P',first),'')
                self.assertEqual(git('rev-parse',f'release/avm/test/0/{rid}-0^{{}}'),first)
                source['derived_from']=first
                with self.assertRaises(ValueError):
                    publish.snapshot(row,source,'imports',tree,'2'*40,'kernel',1)
                source['derivation_evidence']='test fixture'
                second=publish.snapshot(row,source,'imports',tree,'2'*40,'kernel',1)
                self.assertEqual(git('rev-parse',second+'^'),first)
                self.assertEqual(git('for-each-ref','refs/heads'),'')
