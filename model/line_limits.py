"""Diagnostic probe: fetches JAO Nordic Flow-Based CNEC limits (fmax, frm, ram) for Swedish TSO elements on sample December 2026 days (11:00-11:15 UTC) and prints them to stdout."""
import json,urllib.request
from concurrent.futures import ThreadPoolExecutor
def g(d):
    url=f'https://publicationtool.jao.eu/nordic/api/data/fbDomainShadowPrice?Filter=%7B%7D&FromUtc=2026-12-{d:02d}T11:00:00.000Z&ToUtc=2026-12-{d:02d}T11:15:00.000Z&Skip=0&Take=3000'
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'python'}),timeout=40) as resp:
            data=json.load(resp)['data']
        return d,[x for x in data if str(x.get('tso','')).upper().startswith('S')]
    except Exception as e:return d,str(e)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as e:
        for d,r in e.map(g,(15,21,23,24,27)):
            if isinstance(r,str):print(d,r);continue
            q={str(x['cnecName']):(x['fmax'],x['frm'],x['ram']) for x in r if 'nitt' in (str(x['cnecName'])+str(x['cneName'])) or 'PTC' in str(x['cneType']) or str(x['cneType']).upper()=='OUTAGE'}
            print(d,len(r),{k:v for k,v in q.items() if v[0] and v[0]>2500} or [x['cnecName'] for x in r][:8])
