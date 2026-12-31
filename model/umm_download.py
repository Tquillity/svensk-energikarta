from paths import DATA
import json,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
def fetch_json(url):
    err=None
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'python'}),timeout=60) as r:
                return json.load(r)
        except Exception as e:
            err=e;time.sleep(2*(i+1))
    raise RuntimeError(f'Failed to fetch {url}: {err}')
def get(a):
    b,e=a;o=[];s=0;total=None
    while 1:
        u=f'https://ummapi.nordpoolgroup.com/messages?limit=500&skip={s}&fuelTypes=14&areas=10Y1001A1001A46L&includeOutdated=false&eventStartDate={b}T00:00:00Z&eventStopDate={e}T00:00:00Z'
        j=fetch_json(u)
        total=j.get('total')
        o+=j['items'];s+=500
        if len(j['items'])<500:break
    return o,total
P=[(f'{y}-01-01',f'{y+1}-01-01') for y in range(2018,2027)]
R={}
with ThreadPoolExecutor(3) as x:
    for p,(o,t) in zip(P,x.map(get,P)):
        print(p[0],len(o),t)
        for i in o:
            k=i['messageId']
            if k not in R or i['version']>R[k]['version']:R[k]=i
DATA.mkdir(parents=True,exist_ok=True)
json.dump(list(R.values()),open(DATA/'umm-messages.json','w'))
import collections
print(len(R),collections.Counter((i['eventStatus'],i['isOutdated'],i['unavailabilityType']) for i in R.values()))
print(collections.Counter(u['name'] for i in R.values() for u in (i.get('productionUnits') or [])+(i.get('generationUnits') or [])))
