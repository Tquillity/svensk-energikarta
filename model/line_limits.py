import json,subprocess
from concurrent.futures import ThreadPoolExecutor
def g(d):
    t=subprocess.run(['curl','-sS','-m','40',f'https://publicationtool.jao.eu/nordic/api/data/fbDomainShadowPrice?Filter=%7B%7D&FromUtc=2026-12-{d:02d}T11:00:00.000Z&ToUtc=2026-12-{d:02d}T11:15:00.000Z&Skip=0&Take=3000'],capture_output=True,text=True).stdout
    try:return d,[x for x in json.loads(t)['data'] if x['tso'].upper().startswith('S')]
    except Exception as e:return d,t[:200]
with ThreadPoolExecutor(4) as e:
    for d,r in e.map(g,(15,21,23,24,27,28,29,30,31)):
        if isinstance(r,str):print(d,r);continue
        q={str(x['cnecName'])[:40]:(x['fmax'],x['frm'],x['ram']) for x in r if 'nitt' in (str(x['cnecName'])+str(x['cneName'])) or 'ut' in str(x['cneType']).lower() or 'PTC' in str(x['cneType'])};print(d,len(r),{k:v for k,v in q.items() if v[0] and v[0]>2500} or [x['cnecName'] for x in r][:8])
