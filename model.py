"""TITAN financial reference engine | fully synthetic | SCU bn / annual decimals."""
from pathlib import Path
import itertools, json
import numpy as np
import pandas as pd
from scipy.stats import norm
ROOT=Path(__file__).resolve().parents[1]; D=ROOT/'data'; V=ROOT/'validation'; D.mkdir(exist_ok=True);V.mkdir(exist_ok=True)
SEED=60060; N=16; YEARS=np.arange(2022,2037); BASE=2026; TOL=1e-7; rng=np.random.default_rng(SEED)
ids=[f'TTN{i+1:02}' for i in range(N)]
sectors=['Holding','Bank','Bank','Insurance','Insurance','Lending','Lending','Asset management','Asset management','Infrastructure','Infrastructure','Corporate','Corporate','Corporate','Corporate','Corporate']
names=['Titan Holdings','Aster Bank','Boreal Bank','Cobalt General Insurance','Delta Life','Esker Credit','Fable Finance','Granite Asset Management','Harbor Investments','Ion Renewables','Juniper Transit','Keystone Logistics','Lumen Data','Meridian Consumer','Nova Manufacturing','Orion Services']
fin=np.array([s in ['Bank','Insurance','Lending','Asset management'] for s in sectors]); ins=np.array([s=='Insurance' for s in sectors]); bank=np.array([s=='Bank' for s in sectors])
scale=np.array([45,480,350,290,230,240,160,85,70,180,220,140,120,110,160,95.])
growth=np.array([.04,.055,.061,.052,.047,.074,.068,.08,.07,.055,.06,.065,.085,.055,.06,.07]); margin=np.where(fin,.48,.69); margin[0]=.72
tax=np.full(N,.25); cost_debt=np.where(fin,.045,.062); cost_eq=np.where(fin,.115,.125); term=np.full(N,.025)
pd0=np.where(fin,.022,.035); lgd=np.where(fin,.42,.5); rw=np.where(fin,.55,.80); capfloor=np.where(fin,.12,.16)
# debtor rows, creditor columns. Each cell is one contractual principal, no intra-group ownership investment here.
L=np.zeros((N,N))
for i in range(N):
 for j in [(i+1)%N,(i+3)%N,(i+7)%N]:
  L[i,j]=round(scale[i]*rng.uniform(.012,.035),6)
icp=L.sum(1); icr=L.sum(0); ir=.045
fees=np.zeros((N,N))
for i in range(1,N):fees[i,0]=scale[i]*.002
fp=fees.sum(1);fr=fees.sum(0)
cash=scale*.18; cash[0]+=120; rec=scale*np.where(fin,.52,.18); sec=scale*np.where(fin,.22,.09); ppe=scale*np.where(fin,.06,.56)
debt=scale*np.where(fin,.30,.40); deposits=scale*np.where(bank,.40,np.where(ins,.38,np.where(fin,.20,0)))
trade=scale*np.where(fin,.04,.10)
capital=cash+rec+sec+ppe+icr-debt-deposits-trade-icp
investment=np.zeros(N);investment[0]=capital[1:].sum();capital[0]+=investment[0]
opening=pd.DataFrame(dict(entity_id=ids,year=2021,cash=cash,receivables=rec,securities=sec,ppe=ppe,external_debt=debt,deposits_claims=deposits,trade_payable=trade,ic_receivable=icr,ic_payable=icp,parent_investment=investment,equity=capital,external_revenue=scale*np.where(fin,.12,.34)))
master=pd.DataFrame(dict(entity_id=ids,name=names,sector=sectors,owner=['EXTERNAL']+[ids[0]]*(N-1),ownership=[0]+[1]*(N-1),financial_entity=fin.astype(int),insurance_entity=ins.astype(int),base_growth=growth,opex_ratio=margin,tax_rate=tax,debt_rate=cost_debt,cost_equity=cost_eq,terminal_growth=term,pd=pd0,lgd=lgd,risk_weight=rw,capital_floor=capfloor,fx_exposure_share=np.where(fin,.06,.12)))
edges=pd.DataFrame([(ids[i],ids[j],L[i,j],ir,'internal term loan') for i,j in zip(*np.nonzero(L))],columns=['debtor_id','creditor_id','principal','rate','type'])
fee_edges=pd.DataFrame([(ids[i],ids[j],fees[i,j]) for i,j in zip(*np.nonzero(fees))],columns=['payer_id','recipient_id','annual_fee'])
# yearly operating assumptions independent of outputs.
drivers=[]
for i in range(N):
 for y in YEARS:
  g=growth[i]+(.012*np.sin((y-2021)*1.4+i) if y<=BASE else 0)
  drivers.append([ids[i],y,'historical synthetic' if y<=BASE else 'projection',g,margin[i]+(.012*np.cos(y+i) if y<=BASE else 0),.035,.045,.028,.045,.055,.035,.025,.25, cost_debt[i], .05 if i==0 else 0])
drv=pd.DataFrame(drivers,columns=['entity_id','year','period_type','revenue_growth','opex_ratio','rec_growth','securities_growth','deposits_growth','trade_growth','capex_pct_revenue','depr_pct_open_ppe','debt_growth','tax_rate','debt_rate','dividend_payout'])
def build():
 rows=[]
 for i,id_ in enumerate(ids):
  o=opening.iloc[i].to_dict()
  for _,a in drv[drv.entity_id==id_].iterrows():
   rev=o['external_revenue']*(1+a.revenue_growth); fee_in=fr[i];fee_out=fp[i]; op=rev*a.opex_ratio; dep=o['ppe']*a.depr_pct_open_ppe; capex=rev*a.capex_pct_revenue
   ebit=rev+fee_in-fee_out-op-dep
   interest=o['external_debt']*a.debt_rate; ii=icr[i]*ir; ie=icp[i]*ir
   pretax=ebit-interest+ii-ie; tx=max(0,pretax)*a.tax_rate; ni=pretax-tx; div=max(0,ni)*a.dividend_payout
   r=o['receivables']*(1+a.rec_growth);s=o['securities']*(1+a.securities_growth);p=o['ppe']+capex-dep
   dd=o['external_debt']*(1+a.debt_growth);dp=o['deposits_claims']*(1+a.deposits_growth);tp=o['trade_payable']*(1+a.trade_growth)
   cfo=ni+dep-(r-o['receivables'])+(tp-o['trade_payable'])+(dp-o['deposits_claims'])
   cfi=-capex-(s-o['securities']);cff=dd-o['external_debt']-div; netcf=cfo+cfi+cff
   ca=o['cash']+netcf; eq=o['equity']+ni-div
   assets=ca+r+s+p+icr[i]+investment[i]; liabilities=dd+dp+tp+icp[i]
   row=dict(entity_id=id_,year=a.year,external_revenue=rev,ic_fee_income=fee_in,ic_fee_expense=fee_out,opex=op,depreciation=dep,ebit=ebit,external_interest=interest,ic_interest_income=ii,ic_interest_expense=ie,pbt=pretax,tax=tx,net_income=ni,dividend=div,opening_cash=o['cash'],cash=ca,receivables=r,securities=s,ppe=p,external_debt=dd,deposits_claims=dp,trade_payable=tp,ic_receivable=icr[i],ic_payable=icp[i],parent_investment=investment[i],equity=eq,total_assets=assets,total_liabilities=liabilities,capex=capex,cfo=cfo,cfi=cfi,cff=cff,net_cash_flow=netcf,opening_equity=o['equity'],delta_receivables=r-o['receivables'],delta_trade_payable=tp-o['trade_payable'],delta_securities=s-o['securities'],delta_deposits=dp-o['deposits_claims'],delta_debt=dd-o['external_debt'])
   rows.append(row);o=row
 return pd.DataFrame(rows)
F=build(); assert F.cash.min()>0,(F.cash.min(),F.loc[F.cash.idxmin()])
def consolidate(f):
 g=f.groupby('year').sum(numeric_only=True).reset_index()
 g['gross_assets']=g.total_assets;g['gross_liabilities']=g.total_liabilities;g['gross_equity']=g.equity
 g['total_assets']-=g.ic_receivable+g.parent_investment;g['total_liabilities']-=g.ic_payable;g['equity']-=g.parent_investment
 g['external_ebit']=g.external_revenue-g.opex-g.depreciation
 g['external_pbt']=g.external_ebit-g.external_interest
 return g
G=consolidate(F); B=F[F.year==BASE].reset_index(drop=True); GB=G[G.year==BASE].iloc[0]
# Forecast ratios and budget
rat=F[['entity_id','year']].copy();rat['net_margin']=F.net_income/F.external_revenue;rat['roe']=F.net_income/((F.equity+F.opening_equity)/2);rat['roa']=F.net_income/F.total_assets;rat['debt_equity']=F.external_debt/F.equity;rat['receivable_days']=365*F.receivables/F.external_revenue
rat['interest_coverage']=F.ebit/F.external_interest;rat['capital_employed']=F.equity+F.external_debt-F.cash-F.parent_investment;rat['roic']=np.where(rat.capital_employed>0,F.ebit*(1-.25)/rat.capital_employed,np.nan);rat['eva']=F.ebit*(1-.25)-rat.capital_employed*.10;rat['cash_ratio']=F.cash/(F.trade_payable+F.deposits_claims*.15+F.external_debt*.20+F.ic_payable)
# ratio definitions financial sectors proxies distinct; no regulatory use
budget=F[F.year==BASE][['entity_id','year','external_revenue','opex','net_income']].copy();budget['budget_revenue']=budget.external_revenue/(1+rng.uniform(-.06,.06,N));budget['budget_opex']=budget.opex/(1+rng.uniform(-.04,.04,N));budget['revenue_variance']=budget.external_revenue-budget.budget_revenue;budget['opex_favorable_variance']=budget.budget_opex-budget.opex
# Valuation: stand-alone external operations substitute financial FCFE, corporate FCFF. parent operations only; avoid parent investment/IC double-count.
vals=[];vflows=[];peers=[]
for i,id_ in enumerate(ids):
 base=B.iloc[i];future=F[(F.entity_id==id_)&(F.year>BASE)]
 debt_w=base.external_debt/(base.external_debt+base.equity-investment[i]) if base.equity-investment[i]>0 else .5
 wacc=debt_w*cost_debt[i]*(1-tax[i])+(1-debt_w)*cost_eq[i]
 disc=cost_eq[i] if fin[i] else wacc
 for _,r in future.iterrows():
  external_ebit=r.external_revenue-r.opex-r.depreciation
  if fin[i]:
   e=external_ebit-r.external_interest;net=e-max(e,0)*tax[i]; required_reinvestment=max(0,r.delta_receivables+r.delta_securities)*capfloor[i];flow=net-required_reinvestment
  else:
   net=external_ebit-max(external_ebit,0)*tax[i];required_reinvestment=r.capex-r.depreciation+r.delta_receivables-r.delta_trade_payable;flow=net-required_reinvestment
  y=int(r.year-BASE);vflows.append([id_,r.year,y,'FCFE' if fin[i] else 'FCFF',net,required_reinvestment,flow,disc,flow/(1+disc)**y])
 vf=pd.DataFrame(vflows,columns=['entity_id','year','t','method','aftertax_earnings','reinvestment','cash_flow','discount_rate','pv']); sub=vf[vf.entity_id==id_];pv=sub.pv.sum();tv=sub.cash_flow.iloc[-1]*(1+term[i])/(disc-term[i]);pvt=tv/(1+disc)**10;opval=pv+pvt;bridge=0 if fin[i] else base.cash+base.securities-base.external_debt
 equity=opval+bridge;ev=equity+(base.external_debt-base.cash-base.securities) if fin[i] else opval
 for k in range(3):
  mult=rng.uniform(8,15) if fin[i] else rng.uniform(5,10); metric=base.net_income if fin[i] else base.external_revenue-base.opex
  peers.append([id_,f'PEER-{i+1:02}-{k+1}', 'P/E' if fin[i] else 'EV/EBITDA',mult,metric,mult*metric+(0 if fin[i] else bridge)])
 vals.append([id_,'FCFE' if fin[i] else 'FCFF',wacc,disc,term[i],pv,tv,pvt,bridge,ev,equity])
Val=pd.DataFrame(vals,columns=['entity_id','method','wacc','discount_rate','terminal_growth','pv_explicit','terminal_value','pv_terminal','equity_bridge','enterprise_value','equity_value'])
VF=pd.DataFrame(vflows,columns=['entity_id','year','t','method','aftertax_earnings','reinvestment','cash_flow','discount_rate','pv']);Peers=pd.DataFrame(peers,columns=['entity_id','peer_id','multiple_type','multiple','metric','implied_equity'])
SOTP=Val.equity_value.sum()
sens=[]
for d in [-.02,-.01,0,.01,.02]:
 for g in [-.01,0,.01]:
  z=0
  for i,r in Val.iterrows():
   rate=r.discount_rate+d;gr=r.terminal_growth+g;cf=VF[VF.entity_id==r.entity_id].cash_flow.to_numpy();z+=(cf/(1+rate)**np.arange(1,11)).sum()+cf[-1]*(1+gr)/(rate-gr)/(1+rate)**10+r.equity_bridge
  sens.append([d,g,z])
sensitivity=pd.DataFrame(sens,columns=['discount_shift','growth_shift','sotp_equity'])
# Asset sleeve allocations match 2026 securities balance exactly. Derivative/FX are positive funded synthetic proxy positions; no notional / leverage inferred.
classes=['Equities','Fixed income','Derivatives','FX','Alternatives','Sovereign bonds','Corporate credit','Listed infrastructure']; M=len(classes)
weights=rng.dirichlet([2,3,.5,.5,1,3,2,1],N); H=B.securities.to_numpy()[:,None]*weights
mu=np.array([.09,.045,.055,.025,.08,.04,.06,.075]); vol=np.array([.20,.06,.25,.11,.17,.055,.09,.15]); duration=np.array([0,4,1,0,0,6,3,0]);convex=np.array([0,22,2,0,0,48,14,0])
loads=np.array([.68,.30,.62,.24,.55,.25,.42,.62]);corr=np.outer(loads,loads)+np.diag(1-loads**2);cov=np.outer(vol,vol)*corr
A=H.sum(0);w=A/A.sum();pret=w@mu;pvol=np.sqrt(w@cov@w);rc=w*(cov@w)/pvol
portfolio=pd.DataFrame(dict(asset_class=classes,market_value=A,weight=w,expected_return=mu,volatility=vol,duration=duration,convexity=convex,vol_contribution=rc))
hold=pd.DataFrame(H,index=ids,columns=classes).rename_axis('entity_id').reset_index()
port_metrics=pd.DataFrame([dict(market_value=A.sum(),expected_return=pret,volatility=pvol,sharpe=(pret-.03)/pvol,herfindahl=w@w,var95=max(0,A.sum()*(norm.ppf(.95)*pvol-pret)),es95=max(0,A.sum()*(norm.pdf(norm.ppf(.95))/.05*pvol-pret)),duration=w@duration,convexity=w@convex)])
# Risk book base
RWA=B.receivables.to_numpy()*rw+B.securities.to_numpy()*.4+B.ppe.to_numpy()*.75
capital_base=B.equity.to_numpy()-investment
external=B.external_debt.to_numpy()+B.deposits_claims.to_numpy()+B.trade_payable.to_numpy()
base_cash=B.cash.to_numpy(); receiv=B.receivables.to_numpy(); PP=B.ppe.to_numpy()
liquidity_due=.20*B.external_debt.to_numpy()+.15*B.deposits_claims.to_numpy()+B.trade_payable.to_numpy()
risk=pd.DataFrame(dict(entity_id=ids,ead=receiv,pd=pd0,lgd=lgd,ecl=receiv*pd0*lgd,rwa_proxy=RWA,eligible_capital_proxy=capital_base,capital_requirement=RWA*capfloor,capital_surplus=capital_base-RWA*capfloor,liquidity_due=liquidity_due,liquid_assets=base_cash+.75*H.sum(1),liquidity_gap=np.maximum(0,liquidity_due-base_cash-.75*H.sum(1)),refinancing=.20*B.external_debt,rate_dv01=(H@duration)*.0001,fx_exposure=receiv*master.fx_exposure_share,operational_capital=.02*B.external_revenue,insurance_reserve=B.deposits_claims*ins,sovereign_exposure=H[:,5],counterparty_claim=icr))
# Clearing on 2026 external book; parent investment excluded for group loss accounting. all obligation pari passu. Liquidity sales not a separate loss.
nom=external+icp;pi=L/nom[:,None];depth=A*2;impact=.42
def solve(credit,market,runoff,extra,earn,rate,cap=None,liq=None):
 credit=np.atleast_2d(credit);market=np.atleast_2d(market);runoff=np.atleast_2d(runoff);extra=np.atleast_2d(extra);earn=np.atleast_2d(earn);rate=np.atleast_2d(rate)
 n=len(credit);cap=np.zeros(N) if cap is None else np.asarray(cap);liq=np.zeros(N) if liq is None else np.asarray(liq)
 if np.any((credit<0)|(credit>1)) or np.any((market<0)|(market>.9)) or np.any((runoff<0)|(runoff>1)) or np.any(extra<0):raise ValueError('driver outside domain')
 ex=base_cash+receiv*(1-credit)+PP-extra+cap+earn; prices0=1-market; prices=prices0.copy();p=np.broadcast_to(nom,(n,N)).copy();q=np.zeros((n,N));need=liquidity_due+runoff*(B.deposits_claims.to_numpy()+.3*B.external_debt.to_numpy())+np.maximum(rate,0)*B.external_debt.to_numpy()
 initial=((ex+prices@H.T+icr)<nom-1e-6).sum(1)
 for k in range(1,301):
  receipts=p@pi;gap=np.maximum(0,need-base_cash-cap-liq-.30*receipts)
  hv=prices@H.T;qn=np.maximum(q,np.minimum(1,gap/np.maximum(hv,1e-12)))
  pn=np.minimum(prices,np.maximum(.1,prices0*np.exp(-impact*(qn@H)/depth)))
  avail=ex+pn@H.T+receipts;pay=np.minimum(p,np.maximum(0,np.minimum(nom,avail)))
  diff=max(np.max(abs(pay-p)),np.max(abs(pn-prices)),np.max(abs(qn-q)))
  p,prices,q=pay,pn,qn
  if diff<TOL:break
 else:raise RuntimeError('nonconverged')
 receipts=p@pi;avail=ex+prices@H.T+receipts
 direct=credit*receiv+market@H.T+extra;fire=(prices0-prices)@H.T;eq=avail-nom;ext_short=external*(1-p/nom);lgap=np.maximum(0,need-base_cash-cap-liq-.30*receipts-q*(prices@H.T));cs=np.maximum(0,RWA*capfloor-eq);defaults=p<nom-1e-6
 return dict(p=p,prices=prices,q=q,receipts=receipts,available=avail,eq=eq,direct=direct,fire=fire,ext_short=ext_short,liquidity_gap=lgap,capital_short=cs,default=defaults,initial=initial,iterations=k,residual=np.max(abs(p-np.clip(avail,0,nom)),axis=1),need=need)
# deterministic macro shocks. annual 2027 earnings external basis, actual entity tax approximation baseline group tax.
case=[]
def add(name,rev=0,credit=0,market=0,runoff=0,rate=0,fx=0,ops=0,insurance=0,sovereign=0,node=-1,default=0):
 case.append([f'S{len(case):02}',name,rev,credit,market,runoff,rate,fx,ops,insurance,sovereign,node,default])
add('Base')
for x in [.05,.10,.2,.3]:add(f'Recession {x:.0%}',rev=-x,credit=x*.6,market=x*.6,runoff=x)
for x in [.01,.02,.03,.05]:add(f'Rate rise {x:.0%}',rate=x,market=x*2)
for x in [.10,.20,.30]:add(f'FX depreciation {x:.0%}',fx=x,market=x*.25)
for x in [.05,.10,.20,.35]:add(f'Credit deterioration {x:.0%}',credit=x,rev=-x*.3)
for x in [.20,.40,.60,.90]:add(f'Funding runoff {x:.0%}',runoff=x)
for x in [.15,.30,.45,.60]:add(f'Market crash {x:.0%}',market=x,rev=-x*.1)
for x in [.05,.15,.30]:add(f'Insurance claims shock {x:.0%}',insurance=x)
for x in [.10,.25,.50]:add(f'Sovereign debt shock {x:.0%}',sovereign=x,market=x*.25)
for x in [.03,.08,.15]:add(f'Operational loss {x:.0%}',ops=x)
for i in [1,2,3,5,8,9]:add(f'Counterparty failure {ids[i]}',node=i,default=.95,runoff=.25)
add('Combined moderate',rev=-.12,credit=.12,market=.20,runoff=.25,rate=.02,fx=.10,ops=.02,insurance=.10,sovereign=.10)
add('Combined severe',rev=-.30,credit=.30,market=.45,runoff=.65,rate=.045,fx=.30,ops=.06,insurance=.25,sovereign=.25)
add('Systemic extreme',rev=-.45,credit=.50,market=.65,runoff=.90,rate=.07,fx=.45,ops=.10,insurance=.35,sovereign=.25)
S=pd.DataFrame(case,columns=['scenario_id','name','revenue_shock','credit_loss','market_haircut','runoff','rate_shift','fx_depreciation','operational_loss','insurance_loss','sovereign_haircut','override_index','override_credit'])
FY=F[F.year==BASE+1].reset_index(drop=True); base_earn=(FY.external_revenue-FY.opex-FY.depreciation-FY.external_interest-FY.tax).to_numpy()
# credit is incremental receivables impairment. annual earnings includes rate earnings impact and revenue shock, not asset loss. extra non-market loss: currency, operations, insurance.
def transform(a):
 x=np.atleast_2d(a); z=len(x)
 rev,credit,market,runoff,rate,fx,ops,insurance,sovereign=x.T[:9]
 c=np.broadcast_to(credit[:,None],(z,N)).copy()
 m=np.clip(market[:,None]*np.array([1.3,.65,1.2,.6,1.05,.8,.9,1.1])+sovereign[:,None]*np.eye(M)[5]+rate[:,None]*duration,0,.9)
 u=np.broadcast_to(runoff[:,None],(z,N)).copy()
 e=base_earn+rev[:,None]*FY.external_revenue.to_numpy()*(1-margin)*(1-tax)-rate[:,None]*B.external_debt.to_numpy()*(1-tax)
 extra=fx[:,None]*risk.fx_exposure.to_numpy()+ops[:,None]*B.external_revenue.to_numpy()+insurance[:,None]*risk.insurance_reserve.to_numpy()
 r=np.broadcast_to(rate[:,None],(z,N)).copy()
 return c,m,u,extra,e,r
def metrics(o,e,cap=0):
 loss=(o['direct']+o['fire']).sum(1); defaults=o['default'].sum(1); earnings=e.sum(1)-loss;eq=GB.equity+earnings+cap
 # group valuation mark-down proxy, not stochastic re-DCF: DCF baseline less loss plus capitalised earnings delta (5x) 
 value=SOTP-loss+5*(e.sum(1)-base_earn.sum())
 return dict(economic_loss=loss,net_income=earnings,consolidated_equity=eq,sotp_equity_proxy=value,defaults=defaults,initial_defaults=o['initial'],secondary_defaults=defaults-o['initial'],external_payment_shortfall=o['ext_short'].sum(1),capital_shortfall=o['capital_short'].sum(1),liquidity_gap=o['liquidity_gap'].sum(1),distressed=((eq<.08*GB.total_assets)|(defaults>=4)|(o['liquidity_gap'].sum(1)>100)).astype(int),clearing_residual=o['residual'])
details=[];summ=[];mkt=[];sd=[]
for _,s in S.iterrows():
 a=s.iloc[2:11].to_numpy(float);c,m,u,x,e,r=transform(a)
 if s.override_index>=0:c[0,int(s.override_index)]=s.override_credit
 o=solve(c,m,u,x,e,r);met=metrics(o,e)
 summ.append(dict(scenario_id=s.scenario_id,name=s['name'],**{k:float(v[0]) for k,v in met.items()},iterations=o['iterations']))
 for i,id_ in enumerate(ids):
  details.append([s.scenario_id,id_,nom[i],o['p'][0,i],o['receipts'][0,i],o['eq'][0,i],o['direct'][0,i],o['fire'][0,i],o['ext_short'][0,i],o['capital_short'][0,i],o['liquidity_gap'][0,i],int(o['default'][0,i]),e[0,i],o['available'][0,i],o['q'][0,i],o['need'][0,i]])
  sd.append([s.scenario_id,id_,c[0,i],u[0,i],x[0,i],e[0,i],r[0,i]])
 for j,cl in enumerate(classes):mkt.append([s.scenario_id,cl,m[0,j],o['prices'][0,j],float(o['q'][0]@H[:,j])])
SS=pd.DataFrame(summ);SD=pd.DataFrame(details,columns=['scenario_id','entity_id','nominal','payment','receipts','signed_equity','direct_loss','fire_sale_loss','external_shortfall','capital_shortfall','liquidity_gap','default','earnings_before_shock_loss','available','sale_fraction','liquidity_need']);SM=pd.DataFrame(mkt,columns=['scenario_id','asset_class','initial_haircut','terminal_price','sold_nominal']);ED=pd.DataFrame(sd,columns=['scenario_id','entity_id','credit_loss','runoff','extra_loss','earnings','rate_shift'])
# Reverse stress: grid on correlated shock intensity, first breach, no false precision.
reverse=[]
for t in np.linspace(0,1,101):
 a=np.array([-.4,.45,.6,.85,.06,.35,.08,.3,.25])*t;c,m,u,x,e,r=transform(a);o=solve(c,m,u,x,e,r);d=metrics(o,e);reverse.append(dict(intensity=t,**{k:float(v[0]) for k,v in d.items()}))
Reverse=pd.DataFrame(reverse)
# MC uses correlated macro, credit, market, liquidity, rates, FX, operation, claims, sovereign latent drivers; each path same nonlinear solve.
mc_load=np.array([.7,.75,.7,.65,.32,.5,.35,.35,.55]);mc_corr=np.outer(mc_load,mc_load)+np.diag(1-mc_load**2)
def draws(seed,n):
 rg=np.random.default_rng(seed);z=rg.standard_normal((n,9))@np.linalg.cholesky(mc_corr).T
 a=np.column_stack([-.035-.09*z[:,0],np.clip(.025+.075*z[:,1],0,.8),np.clip(.035+.16*z[:,2],0,.85),np.clip(.10+.20*z[:,3],0,1),np.clip(.005+.018*z[:,4],-.03,.10),np.clip(.03+.09*z[:,5],0,.6),np.clip(.006+.018*z[:,6],0,.2),np.clip(.015+.055*z[:,7],0,.5),np.clip(.015+.06*z[:,8],0,.5)])
 a[:,0]=np.clip(a[:,0],-.6,.3)
 return a
def simulate(seed,n):
 a=draws(seed,n);rows=[];flags=[]
 for k in range(0,n,750):
  aa=a[k:k+750];c,m,u,x,e,r=transform(aa);o=solve(c,m,u,x,e,r);v=metrics(o,e);v['portfolio_loss']=(1-o['prices'])@A
  frame=pd.DataFrame(v);frame.insert(0,'path_id',np.arange(k+1,k+1+len(aa)));rows.append(frame);flags.append(o['default'])
 return pd.concat(rows,ignore_index=True),np.vstack(flags),a
MC,flags,draw=simulate(SEED,30000); replicate,rf,rd=simulate(SEED,128)
quant=[]
for col in ['net_income','consolidated_equity','sotp_equity_proxy','economic_loss','portfolio_loss','capital_shortfall','liquidity_gap','defaults']:
 x=MC[col].to_numpy();q=np.quantile(x,[.01,.05,.5,.95,.99]);quant.append([col,x.mean(),*q,x[x>=q[-1]].mean()])
MQ=pd.DataFrame(quant,columns=['metric','mean','p01','p05','p50','p95','p99','upper_es99'])
# allocation grid with actual common budget: investments/expansion represented as capex cash consumption and benefits, debt reduction lowers next-year financing expense,
# capital and liquidity transfer from holding cash (no group capital creation), group liquidity reserves retained. intervention cost tradeoffs.
severe=S.iloc[-2];c,m,u,x,e,r=transform(severe.iloc[2:11].to_numpy(float));budget_total=100
# parent funding feasibility: reserve at least 25% holding cash. cash transferred to recipients as support, parent accounts net negative (allow cap negative in internal engine).
base_sev=metrics(solve(c,m,u,x,e,r),e)
alloc=[]
for capital_amt,liq_amt,repay,expand,invest,infra,reduce in itertools.product([0,25,50],[0,25,50],[0,25],[0,25],[0,25],[0,25],[0,25]):
 spent=capital_amt+liq_amt+repay+expand+invest+infra+reduce; reserve=budget_total-spent
 feasible=spent<=budget_total and spent<=base_cash[0]*.75 and reserve>=15
 if feasible:
  cap=np.zeros(N);lq=np.zeros(N);cap[1:]=capital_amt*np.maximum(0,-solve(c,m,u,x,e,r)['eq'][0,1:]);cap[1:]=cap[1:]/max(cap[1:].sum(),1e-10)*capital_amt if capital_amt else 0
  cap[0]=-capital_amt-liq_amt-repay-expand-invest-infra-reduce;lq[1:]=liq_amt/(N-1)
  # repay and investment amounts are modelled as liquidity use only at stress opening; repay benefit and expansion project NPV are separate future opportunity proxies.
  xx=x*(1-min(.4,reduce/100));oo=solve(c,m,u,xx,e,r,cap,lq);vv=metrics(oo,e)
  loss=vv['external_payment_shortfall'][0];gap=vv['liquidity_gap'][0];short=vv['capital_shortfall'][0]
  strategic_npv=.16*expand+.09*invest+.13*infra+.045*repay
  risk_utility=(base_sev['external_payment_shortfall'][0]-loss)+(base_sev['liquidity_gap'][0]-gap)-.2*spent
  blended=risk_utility+strategic_npv
 else:loss=gap=short=strategic_npv=risk_utility=blended=np.nan
 alloc.append([capital_amt,liq_amt,repay,expand,invest,infra,reduce,reserve,spent,int(feasible),loss,gap,short,strategic_npv,risk_utility,blended])
Alloc=pd.DataFrame(alloc,columns=['capital_transfer','liquidity_transfer','debt_repayment','expansion','investment','infrastructure','risk_reduction','unallocated_reserve','cash_use','feasible','external_shortfall','liquidity_gap','capital_shortfall','strategic_npv_proxy','risk_utility','blended_score'])
# M&A synthetic cash/debt deal external target no consolidation of existing subsidiaries
ma=[]
for price in [100,150,200]:
 for synergy in [0,10,20]:
  for debt_share in [.3,.6]:
   target_ni=12;interest=price*debt_share*.065;delta_ni=target_ni+synergy*.75-interest*.75;cash_use=price*(1-debt_share);ma.append([price,synergy,debt_share,price*debt_share,cash_use,delta_ni,GB.net_income+delta_ni,GB.external_debt+price*debt_share,(target_ni+synergy*.75)/.12-price])
MA=pd.DataFrame(ma,columns=['price','pretax_synergy','debt_share','new_debt','cash_use','incremental_ni','proforma_ni','proforma_debt','value_creation_proxy'])
# output and validation
def matrix(x,row,cols):return pd.DataFrame(x,index=row,columns=cols).rename_axis('row_id').reset_index()
files={'entity_master':master,'opening_balances':opening,'annual_drivers':drv,'entity_statements':F,'consolidated_statements':G,'intercompany_loans':edges,'intercompany_fees':fee_edges,'liability_matrix':matrix(L,ids,ids),'relative_liability_matrix':matrix(pi,ids,ids),'financial_ratios':rat,'budget_variance':budget,'valuation':Val,'valuation_cashflows':VF,'synthetic_peers':Peers,'valuation_sensitivity':sensitivity,'ma_scenarios':MA,'portfolio_holdings':hold,'portfolio_assets':portfolio,'portfolio_correlation':matrix(corr,classes,classes),'portfolio_covariance':matrix(cov,classes,classes),'portfolio_metrics':port_metrics,'risk_register':risk,'scenario_catalog':S,'scenario_entity_drivers':ED,'scenario_market':SM,'stress_summary':SS,'stress_entity':SD,'reverse_stress':Reverse,'mc_paths':MC,'mc_drivers':pd.DataFrame(draw,columns=list(S.columns[2:11])).assign(path_id=MC.path_id),'mc_default_flags':pd.DataFrame(flags.astype(int),columns=ids).assign(path_id=MC.path_id),'mc_correlation':matrix(mc_corr,list(S.columns[2:11]),list(S.columns[2:11])),'mc_quantiles':MQ,'mc_entity_default':pd.DataFrame({'entity_id':ids,'default_probability':flags.mean(0)}),'allocation_grid':Alloc,'allocation_best':pd.DataFrame([dict(objective=k,**Alloc.loc[Alloc[k].idxmax()].to_dict()) for k in ['strategic_npv_proxy','risk_utility','blended_score']])}
# score 0-100 transparent weighted dimensions, baseline and scenario. Group distress is model threshold, distinct institutional defaults.
health=SS[['scenario_id','name']].copy();health['capital_score']=np.clip(SS.consolidated_equity/(.20*GB.total_assets),0,1)*100;health['liquidity_score']=np.clip(1-SS.liquidity_gap/100,0,1)*100;health['profit_score']=np.clip(SS.net_income/(max(1,base_earn.sum())),0,1)*100;health['network_score']=(1-SS.defaults/N)*100;health['score']=health[['capital_score','liquidity_score','profit_score','network_score']].to_numpy()@np.array([.35,.25,.2,.2]);health['early_warning']=np.where(SS.distressed>0,'DISTRESS',np.where(health.score<65,'WATCH','NORMAL'));files['executive_health']=health
files['mc_summary']=pd.DataFrame([dict(paths=len(MC),seed=SEED,distress_probability=MC.distressed.mean(),mean_equity=MC.consolidated_equity.mean(),portfolio_var99=MC.portfolio_loss.quantile(.99),portfolio_es99=MC.loc[MC.portfolio_loss>=MC.portfolio_loss.quantile(.99),'portfolio_loss'].mean(),mean_liquidity_gap=MC.liquidity_gap.mean(),mean_capital_shortfall=MC.capital_shortfall.mean())])
for name,df in files.items():df.to_csv(D/(name+'.csv'),index=False,float_format='%.12g')
tests=[]
def test(group,desc,expected,actual,tol=1e-7):
 expected=float(expected);actual=float(actual);tests.append([f'V{len(tests)+1:06}',group,desc,expected,actual,tol,'PASS' if np.isfinite(actual) and abs(actual-expected)<=tol else 'FAIL'])
for _,r in F.iterrows():
 tag=f"{r.entity_id}/{r.year}"
 for lab,ex,act in [('BS',r.total_assets,r.total_liabilities+r.equity),('Cash roll',r.cash,r.opening_cash+r.cfo+r.cfi+r.cff),('Equity roll',r.equity,r.opening_equity+r.net_income-r.dividend),('Income',r.net_income,r.pbt-r.tax),('CF total',r.net_cash_flow,r.cfo+r.cfi+r.cff),('PBT',r.pbt,r.ebit-r.external_interest+r.ic_interest_income-r.ic_interest_expense),('CFO',r.cfo,r.net_income+r.depreciation-r.delta_receivables+r.delta_trade_payable+r.delta_deposits),('CFI',r.cfi,-r.capex-r.delta_securities),('CFF',r.cff,r.delta_debt-r.dividend),('IC interest',r.ic_interest_income,r.ic_receivable*ir)]:
  test(lab,tag,ex,act)
for _,g in G.iterrows():
 for lab,ex,act in [('Consolidated BS',g.total_assets,g.total_liabilities+g.equity),('Elimination',g.ic_receivable,g.ic_payable),('Elimination fee',g.ic_fee_income,g.ic_fee_expense),('Elimination interest',g.ic_interest_income,g.ic_interest_expense),('Elimination PBT',g.pbt,g.external_pbt),('Equity elimination',g.gross_equity-g.parent_investment,g.equity),('Consolidated CF',g.cash,g.opening_cash+g.net_cash_flow)]:test(lab,str(g.year),ex,act)
for i,row in rat.iterrows():
 f=F.iloc[i];test('Ratios',f'{row.entity_id}/{row.year} margin',row.net_margin,f.net_income/f.external_revenue);test('Ratios',f'{row.entity_id}/{row.year} ROE',row.roe,2*f.net_income/(f.equity+f.opening_equity))
for i,row in Val.iterrows():
 z=VF[VF.entity_id==row.entity_id];test('DCF',row.entity_id,row.equity_value,sum(r.cash_flow/(1+r.discount_rate)**r.t for _,r in z.iterrows())+row.terminal_value/(1+row.discount_rate)**10+row.equity_bridge)
 test('ECL',ids[i],risk.ecl.iloc[i],risk.ead.iloc[i]*pd0[i]*lgd[i])
 test('Holding tie',ids[i],B.securities.iloc[i],H[i].sum())
 test('Exposure row',ids[i],nom[i],external[i]+L[i].sum())
for k,r in SD.iterrows():
 i=ids.index(r.entity_id);s=SS[SS.scenario_id==r.scenario_id].iloc[0]
 test('Clearing fixed point',f'{r.scenario_id}/{r.entity_id}',r.payment,min(r.nominal,max(0,r.available)),1e-6)
 test('External shortfall',f'{r.scenario_id}/{r.entity_id}',r.external_shortfall,external[i]*(1-r.payment/r.nominal))
 test('Equity',f'{r.scenario_id}/{r.entity_id}',r.signed_equity,r.available-r.nominal)
 test('Capital',f'{r.scenario_id}/{r.entity_id}',r.capital_shortfall,max(0,RWA[i]*capfloor[i]-r.signed_equity))
 test('Default flag',f'{r.scenario_id}/{r.entity_id}',r.default,int(r.payment<r.nominal-1e-6),0)
 test('Economic loss bridge',f'{r.scenario_id}/{r.entity_id}',r.signed_equity,capital_base[i]+r.earnings_before_shock_loss-r.direct_loss-r.fire_sale_loss-(icr[i]-r.receipts),1e-6)
for _,s in SS.iterrows():
 z=SD[SD.scenario_id==s.scenario_id];test('Group loss',s.scenario_id,s.economic_loss,z.direct_loss.sum()+z.fire_sale_loss.sum());test('Group equity',s.scenario_id,s.consolidated_equity,GB.equity+s.net_income);test('Group defaults',s.scenario_id,s.defaults,z.default.sum(),0)
for i in range(len(replicate)):
 for col in ['economic_loss','consolidated_equity','defaults','portfolio_loss','capital_shortfall','liquidity_gap']:
  test('MC reproducibility',f'path {i+1} {col}',MC[col].iloc[i],replicate[col].iloc[i],1e-5)
for i,r in Alloc.iterrows():
 f=int(r.cash_use<=100 and r.cash_use<=base_cash[0]*.75 and r.unallocated_reserve>=15);test('Optimisation feasibility',f'candidate {i+1}',f,r.feasible,0);test('Budget balance',f'candidate {i+1}',100,r.cash_use+r.unallocated_reserve)
test('Portfolio','weight sum',1,w.sum());test('Portfolio','variance',pvol**2,sum(w[i]*w[j]*cov[i,j] for i in range(M) for j in range(M)));test('Portfolio','risk contribution',pvol,rc.sum())
test('Sensitivity','base SOTP',SOTP,sensitivity.loc[(sensitivity.discount_shift==0)&(sensitivity.growth_shift==0),'sotp_equity'].iloc[0])
T=pd.DataFrame(tests,columns=['case_id','group','description','expected','actual','tolerance','status']);T.to_csv(V/'validation_cases.csv',index=False,float_format='%.12g')
print('TOTAL',len(T),T.status.value_counts().to_dict(),'sotp',SOTP,'group',GB.total_assets,GB.equity,GB.net_income,'cash parent',base_cash[0], 'feasible',Alloc.feasible.sum());print(SS.tail(4).to_string(index=False));print(files['mc_summary'].to_string(index=False));print('reverse',Reverse[Reverse.distressed==1].head(1).to_string(index=False))
if not T.status.eq('PASS').all():print(T[T.status!='PASS'].head(20));raise RuntimeError('validation failures')
