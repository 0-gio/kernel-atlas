"""Preserve unmerged target files when an OpenWrt SDK needs an external BSP."""
from pathlib import Path
import json,re,sys
import libarchive
import extract as ex
from routers import inventory
from openwrt_source import digest,bases

def prepare(row,archive,work):
    version='3.10.108'
    source=work/f'linux-{version}.tar.xz'
    if digest(source)!=bases[version]: raise ValueError('Linux checksum')
    if digest(archive)==bases[version]:raise ValueError('expected vendor SDK')
    base=ex.extract(dict(bytes=str(source.stat().st_size)),source,work)
    c,=base['components']
    files={}
    with libarchive.file_reader(str(archive)) as entries:
        for entry in entries:
            if not entry.isreg:continue
            match=re.search(r'(?:^|/)target/linux/((?:generic|ramips)/.+)$',entry.pathname)
            if not match:continue
            name=match[1]
            if '..' in name.split('/') or '.git' in name.lower().split('/'):raise ValueError(name)
            if re.match(r'(generic|ramips)/(files|patches|config)-3\.10\.108(/|$)|ramips/(Makefile|mt7621/)',name):
                files[name]=('100755' if entry.mode&0o100 else '100644',b''.join(entry.get_blocks()))
    configs={}
    for name in ['generic/config-3.10.108','ramips/config-3.10.108','ramips/mt7621/config-3.10.108','ramips/mt7621/config-default']:
        if name not in files:continue
        for line in files[name][1].decode('latin1').splitlines():
            match=re.match(r'(?:# )?(CONFIG_\w+)(?:=| is not set)',line)
            if match:configs[match[1]]=line
    configs['CONFIG_MIPS']='CONFIG_MIPS=y'
    data=('\n'.join(configs.values())+'\n').encode()
    import hashlib
    h=hashlib.sha256(data).hexdigest()
    (work/h).write_bytes(data)
    c.update(package=ex.store_tree('linux',files),package_path='target/linux/{generic,ramips}',
             profile='mt7621',config=h,overlay=version)
    return dict(row,sha256=digest(archive),components=[c],configs={'mt7621/linux.config':h},
                base_url=f'https://cdn.kernel.org/pub/linux/kernel/v3.x/{source.name}',
                base_sha256=bases[version],overlay=True,
                issue='The vendor patches assume a modified MediaTek base. Linux is the pristine base candidate. The packages branch preserves the vendor target files. CI checks patch application before compilation.')

if __name__=='__main__':
    source=Path(sys.argv[1]).resolve()
    print(json.dumps(prepare(inventory()[source.stem],source,source.parent),indent=2))
