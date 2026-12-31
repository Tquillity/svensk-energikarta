"""Cost against value per option. Usage: python3 roadmap_costs.py OUT.json [ECON.json]. Billion kr. EUR 11.2 kr."""
import json,sys
O=json.load(open(sys.argv[1]));E=11.2/1000 # EUR/kW x GW x E = bn kr
ann=lambda r,n:r/(1-(1+r)**-n)
SCALE_2026=365/359 # 2026 model data covers 359 days (Jan 1 - Dec 25); annualize before dividing by 365-day cost
def capex_range(gw,eur):
    m=gw*eur*E;return (m*.9,m,m*1.15)
W5=capex_range(2,1410);W10=capex_range(2,1320)
# Biomass fuel cost at 0.43 kr/kWh (365 kr/MWh / 0.85 electrical marginal eff., matching #forest-wood):
# 2|chp = 50 MW * 4,368 winter h = 0.2184 TWh/yr -> 0.094 bn kr/yr fuel (+ 0.02 fixed O&M)
# 5|forest = 110 MW * 4,368 winter h = 0.4805 TWh/yr -> 0.207 bn kr/yr fuel (+ 0.19 fixed O&M)
# Onshore wind O&M aligned with #wind-method (Fraunhofer ISE: EUR 32/kW/yr + EUR 7/MWh on ~4.83 TWh/yr for 2 GW)
WIND_OM=32*2*E+7*4.83*E
# key: name, capex low, mid, high, yearly running cost bn, life years, building years for interest
C={'1|standby':('Standing gas and oil plants',0,0,0,.21,1,0),
'2|homes':('Heat pumps and insulation',2.6,4.4,6.2,0,18,0),
'2|chp':('More power from heat plants',.8,1.0,2.2,.02+.2184*.43,20,0),
'2|batt2':('Two 1 GWh battery parks',5.6,5.9,6.2,.148,15,0), # 15 yr economic life reflecting ~1.6%/yr degradation without mid-life repowering
'1|lines1':('Quick steps on the lines',4,4,4,.04,30,0),
'5|wind5':('2 GW wind on land in the south',*W5,WIND_OM,25,1),
'5|forest':('Forest-fuelled heat and power',5,7.5,10,.19+.4805*.43,30,2),
'5|offshore':('Kriegers Flak, 650 MW at sea',27,32,38,102.5*.65*E,25,3),
'5|gas':('New gas plant, 500 MW',5.6,7,9.3,25*.5*E,40,3),
'5|solar':('Solar, 500 MW',2.9,.5*873*E,.5*873*E*1.15,9.2*.5*E,30,1),
'10|nordsyd':('NordSyd lines',53,53,64,.3,50,4),
'10|wind10':('2 GW more wind on land',*W10,WIND_OM,25,1),
'10|smr':('Three small reactors',100,115,190,2.2,60,7),
'later|smr':('Three small reactors',100,115,190,2.2,60,7),
'later|keep3':('Keep three old reactors 20 more years',25,30,34,95.3*3.507*E+3.507*8.76*.73*.07,20,2)}
mix=lambda v:.8*v['2025']+.2*(v['2026']*SCALE_2026)
def cost(c,r,i=2):return c[i]*(1+r)**(c[6]/2)*(ann(r,c[5]) if c[i] else 0)+c[4]
res={}
for k,c in C.items():
    d=dict(name=c[0],capex=c[1:4],cost4=cost(c,.04),cost4lo=cost(c,.04,1),cost4hi=cost(c,.04,3),cost7=cost(c,.07))
    for case in O:
        v=O[case]['opt'][k]['value'];s=-1 if 'keep' in k else 1
        d[case]=dict(y25=s*v['2025']/1000,y26=s*v['2026']*SCALE_2026/1000,mix=s*mix(v)/1000)
    res[k]=d;f,g=d['flat:1.0']['mix'],d['grow:1.0']['mix']
    print(f"{k:14s} capex {c[1]:.1f}-{c[2]:.1f}-{c[3]:.1f} cost/yr {d['cost4']:.2f} ({d['cost4lo']:.2f}-{d['cost4hi']:.2f}) 7%:{d['cost7']:.2f} | flat {f:.2f} grow {g:.2f} | B/C flat {f/d['cost4']:.2f} grow {g/d['cost4']:.2f} dear {d['flat:1.0']['y26']/d['cost4']:.2f} | 7% grow {g/d['cost7']:.2f} | flex .5/2 {d['flat:0.5']['mix']:.2f}/{d['flat:2.0']['mix']:.2f}")
for k in('1|reactors','1|saving'):
    v=O['flat:1.0']['opt'][k]['value'];print(k,mix(v)/1000,v)
if len(sys.argv)>2:json.dump(res,open(sys.argv[2],'w'),indent=1)
