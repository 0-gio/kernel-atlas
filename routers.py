"""Group router hardware records by disclosure and recover component trees."""
import csv, hashlib, json, re, sys
from pathlib import Path
import extract as ex

def inventory():
    rows = {}
    with (ex.ROOT/'routers.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            url = r['GPL source']
            k = ex.key({'url':url})
            download = url
            if url.startswith('https://github.com/'):
                org, repo, _, rev = url.split('/')[3:7]
                download = f'https://codeload.github.com/{org}/{repo}/tar.gz/{rev}'
            if r['Manufacturer']=='Google':
                download='git+https://chromium.googlesource.com/chromiumos/third_party/kernel@b4b93b1ca3f929d787ca181406be4464ba588eb0'
            entry = rows.setdefault(k, dict(vendor=r['Manufacturer'], url=url,
                download=download, version=r['Release or file'] or url.split('/')[-1],
                bytes=r['Bytes'], models=[], chips=[]))
            assert entry['url']==url and entry['vendor']==r['Manufacturer']
            entry['models'].append(r['Model and revision'])
            if r['Chip'] not in entry['chips']:
                entry['chips'].append(r['Chip'])
            entry['model']=', '.join(entry['models'])
    return rows

def recover(row,archive,output):
    row=dict(row)
    if not row['bytes']: row['bytes']=str(archive.stat().st_size)
    record=ex.extract(row,archive,output)
    for c in record['components']:
        if c['project']=='linux' and '/build_dir/linux-ltqcpe' in c['path']:
            entry=ex.git('linux','ls-tree',c['tree'],'arch/mips/Kconfig.ifx')
            if entry.startswith(b'120000 '):
                from linked_sources import supplement
                supplement(record,archive)
                break
    return record

if __name__=='__main__':
    source=Path(sys.argv[1])
    print(json.dumps(recover(inventory()[source.stem],source,source.parent),indent=2))
