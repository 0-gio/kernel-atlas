"""Verify component and package Git trees against a downloaded vendor publication."""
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
        if 'base_url' in record:
            from openwrt_source import build
            import shutil
            base=record['base_url'].split('/')[-1]
            shutil.copyfile(archive.parent/base,Path(temp)/base)
            fields=['base_url','base_sha256']
            if record.get('overlay'):
                from sdk_overlay import prepare
                result=prepare(row,archive,Path(temp))
            else:
                result=build(row,archive,Path(temp))
                fields.extend(['patches','layers'])
            for field in fields:
                if result[field]!=record[field]: raise ValueError(field)
        elif 'vendor' in record:
            from routers import recover
            result=recover(row,archive,Path(temp))
        else:
            result=extract(row,archive,Path(temp))
        if 'vendor' in record:
            from router_profiles import profiles
            profiles(result)
        if record.get('supplement_revision') or record.get('config_revision'):
            more=supplement(record,archive,Path(temp))
            result['configs'].update(more['configs'])
            if record.get('supplement_revision'):
                result['components'].extend(more['components'])
        def identity(c):
            return c['project'],c['path'],c.get('source_tree',c['tree']),c['tree'],c.get('package'),c.get('profile') if 'vendor' in record else None
        for component in result['components']:
            publication_tree(component)
        if sorted(map(identity,result['components']))!=sorted(map(identity,record['components'])):
            raise ValueError('component or package tree mismatch')
        for name,digest in record['configs'].items():
            if result['configs'].get(name)!=digest or hashlib.sha256((ROOT/'configs'/digest).read_bytes()).hexdigest()!=digest:
                raise ValueError('configuration mismatch '+name)
        print(key,record['model'],record['version'],len(record['components']),'verified component trees')

if __name__=='__main__':verify(sys.argv[1],Path(sys.argv[2]))
