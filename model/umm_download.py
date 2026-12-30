from paths import DATA
import json,subprocess
from concurrent.futures import ThreadPoolExecutor
def get(a):
    b,e=a;o=[];s=0
    while 1:
        u=f'https://ummapi.nordpoolgroup.com/messages?limit=500&skip={s}&fuelTypes=14&areas=10Y1001A1001A46L&includeOutdated=false&eventStartDate={b}T00:00:00Z&eventStopDate={e}T00:00:00Z'
        t=subprocess.run(['curl','-sS','-m','60',u],capture_output=True,text=True).stdout
        try:j=json.loads(t)
        except Exception:print(a,s,t[:200]);break
        o+=j['items'];s+=500
        if len(j['items'])<500:break
    return o,j.get('total')
P=[(f'{y}-01-01',f'{y+1}-01-01') for y in range(2018,2027)]
R={}
with ThreadPoolExecutor(3) as x:
    for p,(o,t) in zip(P,x.map(get,P)):
        print(p[0],len(o),t)
        for i in o:
            k=i['messageId']
            if k not in R or i['version']>R[k]['version']:R[k]=i
json.dump(list(R.values()),open(DATA/'umm-messages.json','w'))
import collections
print(len(R),collections.Counter((i['eventStatus'],i['isOutdated'],i['unavailabilityType']) for i in R.values()))
print(collections.Counter(u['name'] for i in R.values() for u in (i.get('productionUnits') or [])+(i.get('generationUnits') or [])))
