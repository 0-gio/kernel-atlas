"""Verify component and package Git trees against a downloaded AVM publication."""
import sys,json,tempfile,hashlib
from pathlib import Path
from extract import ROOT,extract,inventory
from supplement import supplement
from publish import publication_tree

def verify(key,archive):
    record=json.loads((ROOT/'releases'/f'{key}.json').read_text())
    row=inventory()[key]
    if 'vendor' in row and not row['bytes']: row['bytes']=record['bytes']
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=record['sha256']:
            raise ValueError('archive checksum mismatch')
    with tempfile.TemporaryDirectory() as temp:
        result=extract(row,archive,Path(temp))
        if record.get('supplement_revision') or record.get('config_revision'):
            more=supplement(record,archive,Path(temp))
            result['configs'].update(more['configs'])
            if record.get('supplement_revision'):
                result['components'].extend(more['components'])
        def identity(c):
            return c['project'],c['path'],c.get('source_tree',c['tree']),c['tree'],c.get('package')
        for component in result['components']:
            publication_tree(component)
        if sorted(map(identity,result['components']))!=sorted(map(identity,record['components'])):
            raise ValueError('component or package tree mismatch')
        for name,digest in record['configs'].items():
            if result['configs'].get(name)!=digest or hashlib.sha256((ROOT/'configs'/digest).read_bytes()).hexdigest()!=digest:
                raise ValueError('configuration mismatch '+name)
        print(key,record['model'],record['version'],len(record['components']),'verified component trees')

if __name__=='__main__':verify(sys.argv[1],Path(sys.argv[2]))
