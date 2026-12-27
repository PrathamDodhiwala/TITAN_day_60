"""Exercise public API on the running local app."""
import json,sys,math
from urllib.request import urlopen,Request
from urllib.error import HTTPError
root=f'http://127.0.0.1:{int(sys.argv[1]) if len(sys.argv)>1 else 8060}'
def call(path,q=None):return json.load(urlopen(Request(root+path,data=None if q is None else json.dumps(q).encode(),headers={'Content-Type':'application/json'}),timeout=90))
def reject(path,q):
 try:call(path,q)
 except HTTPError as e:assert e.code==400,e.code
 else:raise AssertionError('Invalid input accepted')
d=call('/api/initial');assert len(d['entity_master'])==16 and len(d['intercompany_loans'])==48 and len(d['scenario_catalog'])==42
assert sum(x['values'] for x in d['replay'])==1166326 and sum(x['failed'] for x in d['replay'])==0
s=call('/api/calculate',{'scenario_id':'S40'});assert s['summary']['defaults']==2 and abs(s['summary']['economic_loss']-973.703469975)<1e-6
assert len(s['entities'])==16 and len(s['market'])==8
z=call('/api/calculate',{'scenario_id':'S00','overrides':{'credit_loss':.25}});assert z['custom'] and z['summary']['economic_loss']>0
v=call('/api/valuation',{});assert abs(v['total']-3311.013724859)<1e-6
v2=call('/api/valuation',{'discount_shift':.01});assert v2['total']<v['total']
a=call('/api/optimise',{'scenario_id':'S40','budget':100,'reserve':15});assert len(a['rows'])==288 and a['feasible']==78
a2=call('/api/optimise',{'scenario_id':'S40','budget':50,'reserve':20});assert a2['feasible']<a['feasible']
mc=call('/api/simulate',{'paths':1000,'seed':42});assert mc==call('/api/simulate',{'paths':1000,'seed':42})
assert sum(x['count'] for x in mc['hist']['portfolio_loss'])==1000
reject('/api/calculate',{'scenario_id':'invalid'});reject('/api/calculate',{'overrides':{'credit_loss':1.1}});reject('/api/simulate',{'paths':30001});reject('/api/optimise',{'budget':25,'reserve':30});reject('/api/valuation',{'discount_shift':-.05,'growth_shift':.03})
assert 'TITAN' in urlopen(root).read().decode() and 'Command centre' in urlopen(root+'/app.js').read().decode()
print('PASS: initial dataset, severe scenario, custom shock, DCF sensitivity, allocation grid & budget change, seeded simulation, input rejection, HTML and JS.')
