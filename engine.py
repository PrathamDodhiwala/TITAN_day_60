"""TITAN runtime: preserved reference model, live scenario and stochastic calculations."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import types,itertools,math
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
FIN=ROOT/'finance'; DATA=FIN/'data'
# Load only model definitions/initialisation, not the reference script's write/refresh jobs.
source=(FIN/'code/model.py').read_text(encoding='utf-8')
M=types.ModuleType('titan_reference');M.__file__=str(FIN/'code/model.py')
prefix=source.split('details=[];summ=[];mkt=[];sd=[]',1)[0]
mc=source[source.index('mc_load='):source.index('MC,flags,draw=')]
exec(compile(prefix+'\n'+mc,M.__file__,'exec'),M.__dict__)
TABLE={p.stem:pd.read_csv(p) for p in DATA.glob('*.csv') if p.stem not in ('mc_paths','mc_default_flags','mc_drivers')}
DRIVERS=list(M.S.columns[2:11])
BOUNDS=[(-.6,.3),(0,1),(0,.9),(0,1),(-.03,.1),(0,.6),(0,.2),(0,.5),(0,.5)]
def clean(v):
 if isinstance(v,pd.DataFrame):return clean(v.to_dict('records'))
 if isinstance(v,pd.Series):return clean(v.to_dict())
 if isinstance(v,np.ndarray):return clean(v.tolist())
 if isinstance(v,np.generic):return clean(v.item())
 if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [clean(x) for x in v]
 if isinstance(v,float) and not math.isfinite(v):return None
 return v
def bounded(x,k,lo,hi,integer=False):
 if isinstance(x,bool):raise ValueError(k+' must be numeric')
 x=float(x)
 if not np.isfinite(x) or not lo<=x<=hi or (integer and x!=int(x)):raise ValueError(f'{k} must be between {lo} and {hi}')
 return int(x) if integer else x
def scenario(q):
 sid=q.get('scenario_id','S00');s=M.S[M.S.scenario_id==sid]
 if s.empty:raise ValueError('Unknown scenario')
 s=s.iloc[0];a=s[DRIVERS].to_numpy(float);over=q.get('overrides',{})
 for k,v in over.items():
  if k not in DRIVERS:raise ValueError('Unknown driver '+k)
  i=DRIVERS.index(k);a[i]=bounded(v,k,*BOUNDS[i])
 idx=int(s.override_index);shock=float(s.override_credit)
 if 'target' in q:
  target=q['target'];idx=-1 if target=='' else M.ids.index(target)
  shock=bounded(q.get('target_credit',0),'Target impairment',0,1)
 c,m,u,x,e,r=M.transform(a)
 if idx>=0:c[0,idx]=shock
 return s,a,idx,shock,c,m,u,x,e,r
def summary(o,e):return {k:float(v[0]) for k,v in M.metrics(o,e).items()}
def calculate(q):
 s,a,idx,shock,c,m,u,x,e,r=scenario(q);o=M.solve(c,m,u,x,e,r);v=summary(o,e)
 details=pd.DataFrame(dict(entity_id=M.ids,nominal=M.nom,payment=o['p'][0],receipts=o['receipts'][0],signed_equity=o['eq'][0],direct_loss=o['direct'][0],fire_sale_loss=o['fire'][0],external_shortfall=o['ext_short'][0],capital_shortfall=o['capital_short'][0],liquidity_gap=o['liquidity_gap'][0],default=o['default'][0].astype(int),earnings_before_shock_loss=e[0],available=o['available'][0],sale_fraction=o['q'][0],liquidity_need=o['need'][0],credit_loss=c[0],runoff=u[0],extra_loss=x[0],rate_shift=r[0]))
 market=pd.DataFrame(dict(asset_class=M.classes,initial_haircut=m[0],terminal_price=o['prices'][0],sold_nominal=o['q'][0]@M.H))
 h=dict(capital_score=np.clip(v['consolidated_equity']/(.20*M.GB.total_assets),0,1)*100,liquidity_score=np.clip(1-v['liquidity_gap']/100,0,1)*100,profit_score=np.clip(v['net_income']/max(1,M.base_earn.sum()),0,1)*100,network_score=(1-v['defaults']/M.N)*100)
 h['score']=sum(z*w for z,w in zip(h.values(),[.35,.25,.2,.2]));h['early_warning']='DISTRESS' if v['distressed'] else 'WATCH' if h['score']<65 else 'NORMAL'
 return dict(scenario_id=s.scenario_id,name=s['name'],custom=bool(q.get('overrides') or 'target' in q),drivers=dict(zip(DRIVERS,a)),target=M.ids[idx] if idx>=0 else '',target_credit=shock,summary=v,entities=details,market=market,health=h,iterations=o['iterations'])
def valuation(q):
 d=bounded(q.get('discount_shift',0),'discount shift',-.04,.06);g=bounded(q.get('growth_shift',0),'growth shift',-.025,.03);rows=[]
 for _,r in M.Val.iterrows():
  rate=r.discount_rate+d;gr=r.terminal_growth+g
  if rate<=gr:raise ValueError('Discount rate must exceed terminal growth for every entity')
  cf=M.VF[M.VF.entity_id==r.entity_id].cash_flow.to_numpy();pv=(cf/(1+rate)**np.arange(1,11)).sum();term=cf[-1]*(1+gr)/(rate-gr)/(1+rate)**10
  rows.append(dict(entity_id=r.entity_id,method=r.method,discount_rate=rate,terminal_growth=gr,pv_explicit=pv,pv_terminal=term,equity_bridge=r.equity_bridge,equity_value=pv+term+r.equity_bridge))
 return dict(rows=rows,total=sum(x['equity_value'] for x in rows),discount_shift=d,growth_shift=g)
def simulate(q):
 seed=bounded(q.get('seed',M.SEED),'seed',0,2**32-1,True);n=bounded(q.get('paths',30000),'paths',100,30000,True);mc,flags,a=M.simulate(seed,n)
 stats=dict(paths=n,seed=seed,distress_probability=mc.distressed.mean(),mean_equity=mc.consolidated_equity.mean(),portfolio_var99=mc.portfolio_loss.quantile(.99),portfolio_es99=mc.loc[mc.portfolio_loss>=mc.portfolio_loss.quantile(.99),'portfolio_loss'].mean(),mean_liquidity_gap=mc.liquidity_gap.mean(),mean_capital_shortfall=mc.capital_shortfall.mean())
 quant=[];hist={}
 for col in ['net_income','consolidated_equity','sotp_equity_proxy','economic_loss','portfolio_loss','capital_shortfall','liquidity_gap','defaults']:
  x=mc[col].to_numpy();v=np.quantile(x,[.01,.05,.5,.95,.99]);quant.append(dict(metric=col,mean=x.mean(),**dict(zip(['p01','p05','p50','p95','p99'],v)),upper_es99=x[x>=v[-1]].mean()))
  counts,edges=np.histogram(x,bins=24);hist[col]=[dict(low=edges[i],high=edges[i+1],count=int(counts[i])) for i in range(24)]
 return dict(stats=stats,quantiles=quant,hist=hist,entities=[dict(entity_id=i,default_probability=v) for i,v in zip(M.ids,flags.mean(0))])
def optimise(q):
 budget=bounded(q.get('budget',100),'budget',15,250);reserve_min=bounded(q.get('reserve',15),'minimum reserve',0,budget)
 s,a,idx,shock,c,m,u,x,e,r=scenario(q);base=M.solve(c,m,u,x,e,r);bs=summary(base,e);rows=[]
 for ca,lq,re,ex,iv,infra,red in itertools.product([0,25,50],[0,25,50],[0,25],[0,25],[0,25],[0,25],[0,25]):
  spent=ca+lq+re+ex+iv+infra+red;reserve=budget-spent;feasible=spent<=budget and spent<=M.base_cash[0]*.75 and reserve>=reserve_min
  row=dict(capital_transfer=ca,liquidity_transfer=lq,debt_repayment=re,expansion=ex,investment=iv,infrastructure=infra,risk_reduction=red,unallocated_reserve=reserve,cash_use=spent,feasible=int(feasible))
  if feasible:
   cap=np.zeros(M.N);liq=np.zeros(M.N);weights=np.maximum(0,-base['eq'][0,1:]);cap[1:]=ca*weights/max(weights.sum(),1e-10) if ca else 0;cap[0]=-spent;liq[1:]=lq/(M.N-1)
   out=summary(M.solve(c,m,u,x*(1-min(.4,red/100)),e,r,cap,liq),e);npv=.16*ex+.09*iv+.13*infra+.045*re;utility=bs['external_payment_shortfall']-out['external_payment_shortfall']+bs['liquidity_gap']-out['liquidity_gap']-.2*spent
   row.update(external_shortfall=out['external_payment_shortfall'],liquidity_gap=out['liquidity_gap'],capital_shortfall=out['capital_shortfall'],strategic_npv_proxy=npv,risk_utility=utility,blended_score=utility+npv)
  else:row.update({k:None for k in ['external_shortfall','liquidity_gap','capital_shortfall','strategic_npv_proxy','risk_utility','blended_score']})
  rows.append(row)
 valid=[z for z in rows if z['feasible']];best=[dict(objective=k,**max(valid,key=lambda a:a[k])) for k in ['strategic_npv_proxy','risk_utility','blended_score']] if valid else []
 return dict(rows=rows,best=best,scenario_id=s.scenario_id,name=s['name'],budget=budget,reserve=reserve_min,baseline=bs,feasible=len(valid))
def initial():
 val=pd.read_csv(FIN/'validation/validation_cases.csv');groups=val.groupby('group').status.agg(cases='size',passed=lambda x:(x=='PASS').sum()).reset_index();replay_path=ROOT/'application_validation.csv'
 paths=pd.read_csv(DATA/'mc_paths.csv');hist={}
 for col in ['net_income','consolidated_equity','sotp_equity_proxy','economic_loss','portfolio_loss','capital_shortfall','liquidity_gap','defaults']:
  counts,edges=np.histogram(paths[col],bins=24);hist[col]=[dict(low=edges[i],high=edges[i+1],count=int(counts[i])) for i in range(24)]
 return dict(**TABLE,initial=calculate({'scenario_id':'S00'}),reference_validation=groups,replay=pd.read_csv(replay_path) if replay_path.exists() else [],hist=hist)
