"""List AVM hardware publications. Keep every filename, including alternate processors."""
import csv, re, subprocess, concurrent.futures, sys
from urllib.parse import unquote
def get(path):
    assert re.fullmatch('[a-zA-Z0-9._/-]*',path) and '..' not in path
    return subprocess.check_output(['curl','-fsSL','--retry','3','--max-time','60','https://osp.avm.de/'+path]).decode('latin1')
def walk(p):
    rows=[]
    for name,size in re.findall(r'href="([^"]+)">.*?</a>.*?\s+(\d+|-)\s*$',get(p),re.M):
        if name=='../': continue
        if name.endswith('/'):
            rows.extend(walk(p+name))
            continue
        versions=re.findall(r'(?<!\d)(\d{1,2})\.(\d\d)',unquote(name))
        version='%02d.%s'%(int(versions[-1][0]),versions[-1][1]) if versions else 'unknown'
        rows.append((p.split('/')[1],version,int(size),'https://osp.avm.de/'+p+name))
    return rows
if __name__=='__main__':
    dirs=[]
    for family in ('fritzbox','fritzwlan','fritzpowerline','fritzdect','fritzsmart'):
        dirs.extend(family+'/'+d for d in re.findall('href="([^"]+/)"',get(family+'/')) if d!='../')
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        rows=[row for listing in pool.map(walk,dirs) for row in listing]
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['model','version','bytes','url'])
    out.writerows(sorted(rows))
