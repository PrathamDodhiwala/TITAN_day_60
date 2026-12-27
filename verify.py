"""Recompute supplied model outputs; test numeric agreement independently of CSV statuses."""
import numpy as np,pandas as pd
import engine as E
M=E.M;T=E.TABLE;rows=[]
def compare(group,a,b,tol=1e-6):
 a=np.asarray(a,float);b=np.asarray(b,float);assert a.shape==b.shape,(group,a.shape,b.shape)
 mask=np.isclose(a,b,rtol=0,atol=tol,equal_nan=True);err=np.abs(a-b);rows.append(dict(group=group,values=a.size,passed=int(mask.sum()),failed=int(a.size-mask.sum()),max_abs_error=float(np.nanmax(err)) if np.isfinite(err).any() else 0));assert mask.all(),(group,rows[-1])
def tables(name,a,b,keys):
 a=a.sort_values(keys).reset_index(drop=True);b=b.sort_values(keys).reset_index(drop=True)
 assert all(np.allclose(a[k],b[k],rtol=0,atol=1e-9) if pd.api.types.is_numeric_dtype(a[k]) else a[k].equals(b[k]) for k in keys),name
 cols=[c for c in a.select_dtypes(include='number').columns if c in b and c not in keys]
 compare(name,a[cols],b[cols])
tables('Legal statements',M.F,T['entity_statements'],['entity_id','year'])
tables('Consolidation',M.G,T['consolidated_statements'],['year'])
tables('DCF valuation',M.Val,T['valuation'],['entity_id'])
tables('Valuation cash flows',M.VF,T['valuation_cashflows'],['entity_id','year'])
tables('Risk register',M.risk,T['risk_register'],['entity_id'])
tables('Portfolio holdings',M.hold,T['portfolio_holdings'],['entity_id'])
tables('Portfolio asset measures',M.portfolio,T['portfolio_assets'],['asset_class'])
compare('Portfolio aggregate',M.port_metrics.to_numpy(),T['portfolio_metrics'].to_numpy())
summ=[];details=[];market=[];health=[]
for sid in M.S.scenario_id:
 v=E.calculate({'scenario_id':sid});summ.append(dict(scenario_id=sid,**v['summary'],iterations=v['iterations']));d=v['entities'].copy();d['scenario_id']=sid;details.append(d);m=v['market'].copy();m['scenario_id']=sid;market.append(m);health.append(dict(scenario_id=sid,**v['health']))
tables('42 live scenario summaries',pd.DataFrame(summ),T['stress_summary'],['scenario_id'])
tables('672 live entity clearing rows',pd.concat(details),T['stress_entity'],['scenario_id','entity_id'])
tables('336 live market rows',pd.concat(market),T['scenario_market'],['scenario_id','asset_class'])
tables('Executive health',pd.DataFrame(health),T['executive_health'],['scenario_id'])
out=E.optimise({'scenario_id':'S40'});a=pd.DataFrame(out['rows']);keys=['capital_transfer','liquidity_transfer','debt_repayment','expansion','investment','infrastructure','risk_reduction'];tables('Allocation candidate replay',a,T['allocation_grid'],keys)
rev=[]
for t in np.linspace(0,1,101):
 c,m,u,x,e,r=M.transform(np.array([-.4,.45,.6,.85,.06,.35,.08,.3,.25])*t);rev.append(dict(intensity=t,**E.summary(M.solve(c,m,u,x,e,r),e)))
tables('Reverse stress grid',pd.DataFrame(rev),T['reverse_stress'],['intensity'])
mc,flags,drivers=M.simulate(60060,30000)
ref=pd.read_csv(E.DATA/'mc_paths.csv');tables('30,000 correlated path results',mc,ref,['path_id'])
compare('MC default flags',flags.astype(int),pd.read_csv(E.DATA/'mc_default_flags.csv')[M.ids].to_numpy(),0)
compare('MC drivers',drivers,pd.read_csv(E.DATA/'mc_drivers.csv')[E.DRIVERS].to_numpy())
pd.DataFrame(rows).to_csv(E.ROOT/'application_validation.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False));print('TOTAL',sum(r['values'] for r in rows),'FAIL',sum(r['failed'] for r in rows))
