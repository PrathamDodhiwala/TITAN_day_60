from pathlib import Path
import pandas as pd,numpy as np,json,re
P=Path(__file__).resolve().parents[1];D=P/'data'
def read(x):return pd.read_csv(D/(x+'.csv'))
def clean(x):
 if pd.isna(x):return None
 if isinstance(x,np.generic):return x.item()
 return x
def col(i):
 s='';i+=1
 while i:s=chr(65+(i-1)%26)+s;i=(i-1)//26
 return s
def C(headers,key):return col(headers.index(key)+1)
def ref(n,headers,key,row):return f"'{n}'!{C(headers,key)}{row}"
spec=[]
def add(name,h,rows,raw=False,note=''):
 spec.append(dict(name=name,headers=list(h),rows=[[clean(v) for v in row] for row in rows],raw=raw,note=note));return name,list(h)
def raw(n,f,limit=None):
 df=read(f);df=df if limit is None else df.head(limit);return add(n,df.columns,df.itertuples(index=False,name=None),True)
F=read('entity_statements');histor=F[F.year<=2026].reset_index(drop=True);fc=F[F.year>2026].reset_index(drop=True);H=list(F.columns);A=read('annual_drivers');M=read('entity_master');O=read('opening_balances');S=read('stress_summary');V=read('valuation');g=read('consolidated_statements')
HH=list(histor.columns);AH=list(A.columns);MH=list(M.columns);SH=list(S.columns)
def xy(k,r):return C(H,k)+str(r)
def ff(n,key,row,head=H):return '='+ref(n,head,key,row)
# cover first; output dashboard separate
add('Cover',['TITAN','Integrated financial intelligence'],[['Financial operating model','Synthetic diversified group'],['Reporting base','2026'],['Forecast horizon','2027–2036'],['Currency','SCU billions'],['Modules','Read Dashboard and START.HERE']])
# live group output & stress selector 
dh=['Measure','Value','Definition']
dashboard=[['Stress scenario number',1,'1–42; selected stored nonlinear stress run'],['Selected scenario',f"=INDEX('Stress Summary'!C6:C47,C6)",'Scenario snapshot'],['2026 group assets',"='Consolidated'!C10",'SCU bn'],
['2026 consolidated equity',"='Consolidated'!E10",'SCU bn'],['2027 projected profit',"='Consolidated'!H11",'Unstressed forecast'],
['2036 projected revenue',"='Consolidated'!F20",'Unstressed forecast'],['Live SOTP equity',"=SUM('DCF Summary'!K6:K21)",'2026 valuation of projected operations'],
['Selected economic loss',"='Active Stress'!C7",'Direct + incremental fire sale'],['Selected 2027 net income',"='Active Stress'!C8",'Base earnings less incremental loss'],
['Selected consolidated equity',"='Active Stress'!C9",'Opening equity plus scenario earnings'],['Selected valuation proxy',"='Active Stress'!C10",'Live SOTP plus scenario earnings effect and impairment'],
['Selected institutional defaults',"='Active Stress'!C11",'Stored nonlinear clearing result'],['Selected liquidity gap',"='Active Stress'!C12",'Stored nonlinear outcome'],
['Selected group distress',"='Active Stress'!C13",'1 = threshold breach'],['Health score',"='Active Stress'!C14",'0–100 heuristic'],['MC distress probability',"='MC Summary'!D6",'30,000-path snapshot'],
['MC portfolio VaR99',"='MC Summary'!F6",'SCU bn, one-year downside haircut'],['MC portfolio ES99',"='MC Summary'!G6",'SCU bn, conditional tail average']]
add('Dashboard',dh,dashboard,note='Live base forecasts plus separately labelled stored nonlinear stress and simulation results')
# Group consolidated position: 15 rows, no internal double counting and accounting live.
GH=['Year','Assets','Liabilities','Equity','External revenue','External EBIT','Net income','Cash','Operating cash','Investing cash','Financing cash','Opening cash','IC receivables eliminated','IC payable eliminated','Parent holding eliminated','Balance residual','Cash residual','IC fee residual','IC interest residual']
def refs(key,y):
 if y<=2026:return [ref('Historical Statements',H,key,6+i*5+y-2022) for i in range(16)]
 return [ref('Forecast',H,key,6+i*10+y-2027) for i in range(16)]
def total(key,y):return 'SUM('+','.join(refs(key,y))+')'
rows=[]
for y in range(2022,2037):
 r=y-2022+6; rows.append([y,'='+total('total_assets',y)+f'-N{r}-P{r}','='+total('total_liabilities',y)+f'-O{r}','='+total('equity',y)+f'-P{r}','='+total('external_revenue',y),'='+total('ebit',y)+'-'+total('ic_fee_income',y)+'+'+total('ic_fee_expense',y),'='+total('net_income',y),'='+total('cash',y),'='+total('cfo',y),'='+total('cfi',y),'='+total('cff',y),'='+total('opening_cash',y),'='+total('ic_receivable',y),'='+total('ic_payable',y),'='+total('parent_investment',y),f'=C{r}-D{r}-E{r}',f'=I{r}-M{r}-J{r}-K{r}-L{r}','='+total('ic_fee_income',y)+'-'+total('ic_fee_expense',y),'='+total('ic_interest_income',y)+'-'+total('ic_interest_expense',y)])
add('Consolidated',GH,rows)
# Active stress snapshots and live equity/valuation bridge, forecast base earnings from consolidated net income (intragroup cancels).
def idx(key):return f"INDEX('Stress Summary'!{C(SH,key)}6:{C(SH,key)}47,'Dashboard'!C6)"
add('Active Stress',['Measure','Value','Basis'],[
 ['Scenario number',"='Dashboard'!C6",'Reference case selector'],
 ['Economic loss','='+idx('economic_loss'),'Python full clearing and price impact snapshot'],
 ['Stressed net income',f"='Consolidated'!H11+{idx('net_income')}-'Stress Summary'!E6",'Live baseline + stored stress delta'],
 ['Stressed group equity','=Consolidated!E10+C8','Before dividends in stress horizon'],
 ['Stressed SOTP proxy',f"='Dashboard'!C12-C7+5*({idx('net_income')}+C7-'Stress Summary'!E6)",'Live base DCF less direct/fire loss plus 5x earnings delta'],
 ['Defaults','='+idx('defaults'),'Snapshot'],
 ['Liquidity gap','='+idx('liquidity_gap'),'Snapshot'],
 ['Distress','=IF(OR(C9<0.08*Consolidated!C10,C11>=4,C12>100),1,0)','Equity floor, defaults or liquidity'],
 ['Health score',f"=INDEX('Executive Health'!H6:H47,'Dashboard'!C6)",'Stored score, refresh with Python after driver edits']
])
# DCF output, explicit discount rate derived, cashflow sheet below
VH=['Entity','Method','WACC','Discount rate','Terminal growth','PV forecast','Terminal value','PV terminal','Equity bridge','Equity value','Enterprise value']
rows=[]
for i,m in M.iterrows():
 r=i+6; ar=i*5+10; vstart=6+i*10; vend=vstart+9
 b=lambda k:ref('Historical Statements',H,k,ar)
 mref=lambda k:ref('Entity Master',MH,k,r)
 w=f"=({b('external_debt')}/({b('external_debt')}+{b('equity')}-{b('parent_investment')}))*{mref('debt_rate')}*(1-{mref('tax_rate')})+(1-{b('external_debt')}/({b('external_debt')}+{b('equity')}-{b('parent_investment')}))*{mref('cost_equity')}"
 rows.append([m.entity_id,'FCFE' if m.financial_entity else 'FCFF',w,'='+mref('cost_equity') if m.financial_entity else f'=D{r}','='+mref('terminal_growth'),f"=SUM('DCF Cashflows'!I{vstart}:I{vend})",f"='DCF Cashflows'!G{vend}*(1+F{r})/(E{r}-F{r})",f'=H{r}/(1+E{r})^10',0 if m.financial_entity else '='+b('cash')+'+'+b('securities')+'-'+b('external_debt'),f'=G{r}+I{r}+J{r}',f'=K{r}+{b("external_debt")}-{b("cash")}-{b("securities")}' if m.financial_entity else f'=K{r}-J{r}'])
add('DCF Summary',VH,rows)
# Forecast 160 rows: formulas using 2026 actual or prior year and editable drivers.
rows=[]
for i in range(16):
 for k in range(10):
  y=2027+k;r=6+i*10+k;ar=i*5+10;dr=6+i*15+5+k
  p=lambda key:ref('Historical Statements',H,key,ar) if k==0 else xy(key,r-1)
  d=lambda key:ref('Annual Drivers',AH,key,dr)
  a=lambda key:xy(key,r)
  formulas={
 'external_revenue':f'{p("external_revenue")}*(1+{d("revenue_growth")})','ic_fee_income':p('ic_fee_income'),'ic_fee_expense':p('ic_fee_expense'),'opex':f'{a("external_revenue")}*{d("opex_ratio")}','depreciation':f'{p("ppe")}*{d("depr_pct_open_ppe")}',
 'ebit':f'{a("external_revenue")}+{a("ic_fee_income")}-{a("ic_fee_expense")}-{a("opex")}-{a("depreciation")}','external_interest':f'{p("external_debt")}*{d("debt_rate")}','ic_interest_income':p('ic_interest_income'),'ic_interest_expense':p('ic_interest_expense'),
 'pbt':f'{a("ebit")}-{a("external_interest")}+{a("ic_interest_income")}-{a("ic_interest_expense")}','tax':f'MAX(0,{a("pbt")})*{d("tax_rate")}','net_income':f'{a("pbt")}-{a("tax")}','dividend':f'MAX(0,{a("net_income")})*{d("dividend_payout")}',
 'opening_cash':p('cash'),'cash':f'{a("opening_cash")}+{a("net_cash_flow")}','receivables':f'{p("receivables")}*(1+{d("rec_growth")})','securities':f'{p("securities")}*(1+{d("securities_growth")})','ppe':f'{p("ppe")}+{a("capex")}-{a("depreciation")}',
 'external_debt':f'{p("external_debt")}*(1+{d("debt_growth")})','deposits_claims':f'{p("deposits_claims")}*(1+{d("deposits_growth")})','trade_payable':f'{p("trade_payable")}*(1+{d("trade_growth")})','ic_receivable':p('ic_receivable'),'ic_payable':p('ic_payable'),'parent_investment':p('parent_investment'),
 'equity':f'{a("opening_equity")}+{a("net_income")}-{a("dividend")}','total_assets':'+'.join(a(z) for z in ['cash','receivables','securities','ppe','ic_receivable','parent_investment']),'total_liabilities':'+'.join(a(z) for z in ['external_debt','deposits_claims','trade_payable','ic_payable']),
 'capex':f'{a("external_revenue")}*{d("capex_pct_revenue")}','cfo':f'{a("net_income")}+{a("depreciation")}-{a("delta_receivables")}+{a("delta_trade_payable")}+{a("delta_deposits")}','cfi':f'-{a("capex")}-{a("delta_securities")}','cff':f'{a("delta_debt")}-{a("dividend")}','net_cash_flow':f'SUM({a("cfo")}:{a("cff")})','opening_equity':p('equity')}
  for key,orig in [('delta_receivables','receivables'),('delta_trade_payable','trade_payable'),('delta_securities','securities'),('delta_deposits','deposits_claims'),('delta_debt','external_debt')]:formulas[key]=f'{a(orig)}-{p(orig)}'
  rows.append([M.entity_id.iloc[i],y]+['='+formulas[z] for z in H[2:]])
add('Forecast',H,rows)
cfrows=[]
for i,m in M.iterrows():
 for k in range(10):
  r=6+i*10+k;f=lambda key:ref('Forecast',H,key,r); mr=lambda key:ref('Entity Master',MH,key,i+6)
  ebit=f'{f("external_revenue")}-{f("opex")}-{f("depreciation")}'; earnings='='+ebit+('-'+f('external_interest') if m.financial_entity else '')
  net=f'=D{r}-MAX(0,D{r})*{mr("tax_rate")}'
  reinv=f'=MAX(0,{f("delta_receivables")}+{f("delta_securities")})*{mr("capital_floor")}' if m.financial_entity else f'={f("capex")}-{f("depreciation")}+{f("delta_receivables")}-{f("delta_trade_payable")}'
  cfrows.append([m.entity_id,2027+k,earnings,net,reinv,f'=E{r}-F{r}',f"='DCF Summary'!E{i+6}",f'=G{r}/(1+H{r})^{k+1}'])
add('DCF Cashflows',['Entity','Year','Pretax earnings','After-tax earnings','Reinvestment','Cash flow','Discount rate','PV'],cfrows)
# live ratios 2027+; each uses actual forecast rows
rows=[]
for i,x in fc.iterrows():
 r=i+6;f=lambda key:ref('Forecast',H,key,r)
 rows.append([x.entity_id,int(x.year),f'={f("net_income")}/{f("external_revenue")}',f'=2*{f("net_income")}/({f("equity")}+{f("opening_equity")})',f'={f("net_income")}/{f("total_assets")}',f'={f("external_debt")}/{f("equity")}',f'=365*{f("receivables")}/{f("external_revenue")}',f'={f("ebit")}/{f("external_interest")}'])
add('Live Ratios',['Entity','Year','Net margin','ROE','ROA','Debt/equity','Receivable days','Interest coverage'],rows)
# Live portfolio from linked holdings and risk inputs, covariance matrix; variance contribution.
ph=list(read('portfolio_assets').columns);hh=list(read('portfolio_holdings').columns)
rows=[]
for i,r in read('portfolio_assets').iterrows():
 n=i+6;asset=r.asset_class;hcol=C(hh,asset)
 rows.append([asset,f"=SUM('Portfolio Holdings'!{hcol}6:{hcol}21)",f'=C{n}/SUM(C6:C13)',ff('Asset Assumptions','expected_return',n,ph),ff('Asset Assumptions','volatility',n,ph),ff('Asset Assumptions','duration',n,ph),ff('Asset Assumptions','convexity',n,ph),f'=D{n}*E{n}',f"=D{n}*SUMPRODUCT(D6:D13,'Covariance'!{col(i+2)}6:{col(i+2)}13)",f'=D{n}*G{n}'])
add('Live Portfolio',['Asset class','Market value','Weight','Expected return','Volatility','Duration','Convexity','Return contribution','Variance contribution','Duration contribution'],rows)
add('Portfolio Summary',['Measure','Value'],[['Market value',"=SUM('Live Portfolio'!C6:C13)"],['Expected return',"=SUM('Live Portfolio'!I6:I13)"],['Volatility',"=SQRT(SUM('Live Portfolio'!J6:J13))"],['Sharpe',"=(C7-0.03)/C8"],['Duration',"=SUM('Live Portfolio'!K6:K13)"],['Concentration',"=SUMSQ('Live Portfolio'!D6:D13)"],['VaR95',"=MAX(0,C6*(1.64485362695147*C8-C7))"],['ES95',"=MAX(0,C6*(2.06271280750743*C8-C7))"]])
# live credit and capital calculations directly from 2026 historical base
rows=[]
for i,m in M.iterrows():
 r=i+6;ar=i*5+10;b=lambda k:ref('Historical Statements',H,k,ar); mr=lambda k:ref('Entity Master',MH,k,r)
 rows.append([m.entity_id,'='+b('receivables'),'='+mr('pd'),'='+mr('lgd'),f'=C{r}*D{r}*E{r}',f'=C{r}*{mr("risk_weight")}+{b("securities")}*0.4+{b("ppe")}*0.75','='+b('equity')+'-'+b('parent_investment'),f'=G{r}*{mr("capital_floor")}',f'=H{r}-I{r}',f'={b("external_debt")}*0.2+{b("deposits_claims")}*0.15+{b("trade_payable")}',f'={b("cash")}+{b("securities")}*0.75',f'=MAX(0,K{r}-L{r})'])
add('Live Credit Capital',['Entity','EAD','PD','LGD','Expected loss','RWA proxy','Capital proxy','Required capital','Surplus','Liquidity due','Liquid assets','Gap'],rows)
# source & snapshot sheets, full stochastic path data intentionally external
add('Historical Statements',histor.columns,histor.itertuples(index=False,name=None),True)
raw('Annual Drivers','annual_drivers'); raw('Entity Master','entity_master');raw('Opening Balances','opening_balances');raw('Intercompany Loans','intercompany_loans');raw('Intercompany Fees','intercompany_fees');raw('Liability Matrix','liability_matrix');raw('Relative Obligations','relative_liability_matrix')
raw('Ratios Reference','financial_ratios');raw('Budget Variance','budget_variance');raw('Valuation Reference','valuation');raw('DCF Sensitivity','valuation_sensitivity');raw('Comparable Peers','synthetic_peers');raw('M&A Scenarios','ma_scenarios');raw('Portfolio Holdings','portfolio_holdings');raw('Asset Assumptions','portfolio_assets');raw('Covariance','portfolio_covariance');raw('Correlation','portfolio_correlation');raw('Risk Register','risk_register');raw('Scenario Catalog','scenario_catalog');raw('Scenario Drivers','scenario_entity_drivers');raw('Scenario Market','scenario_market');raw('Stress Summary','stress_summary');raw('Clearing Results','stress_entity');raw('Reverse Stress','reverse_stress');raw('MC Summary','mc_summary');raw('MC Quantiles','mc_quantiles');raw('MC Default Probability','mc_entity_default');raw('MC Correlation','mc_correlation');raw('MC Sample','mc_paths',250);raw('Allocation Grid','allocation_grid');raw('Allocation Best','allocation_best');raw('Executive Health','executive_health')
# Independent formula audit against source expected outputs.
rows=[]
for i,z in fc.iterrows():
 r=i+6;rows.append([z.entity_id,int(z.year),f'={ref("Forecast",H,"total_assets",r)}-{ref("Forecast",H,"total_liabilities",r)}-{ref("Forecast",H,"equity",r)}',f'={ref("Forecast",H,"cash",r)}-{ref("Forecast",H,"opening_cash",r)}-{ref("Forecast",H,"net_cash_flow",r)}',f'=IF(MAX(ABS(D{r}),ABS(E{r}))<0.000001,"PASS","FAIL")'])
add('Live Checks',['Entity','Year','Balance residual','Cash residual','Status'],rows)
add('START.HERE',['Task','Instructions'],[['Units','SCU bn; all financial records synthetic; annual decimal rates.'],['Forecast','Edit only projection driver inputs in Annual Drivers. Historical statements stay fixed.'],['Scenario','Dashboard C6 indexes the 42 precomputed nonlinear scenarios.'],['Refresh','Run code/model.py then code/workbook_specs.py and builder for all scenario, MC and optimisation outputs.'],['Separation','Base forecast and DCF are live. Stress results use stored nonlinear losses, defaults and liquidity; group bridge updates with live base.'],['Validation','Full executed cases in validation/validation_cases.csv; workbook sample and live checks.'],['Sensitivity','Grid is Python snapshot, not Excel Data Table; refresh after input changes.']])
# save specs
assert 40<=len(spec)<=60,len(spec)
(P/'code/workbook_spec.json').write_text(json.dumps(spec,allow_nan=False))
T=pd.read_csv(P/'validation/validation_cases.csv')
sample=T.groupby('group',group_keys=False).apply(lambda x:x.sample(min(len(x),max(50,int(len(x)*.30))),random_state=60060),include_groups=False) if False else pd.concat([x.sample(min(len(x),max(50,int(len(x)*.30))),random_state=60060) for _,x in T.groupby('group')]).sort_values('case_id')
(P/'code/validation_spec.json').write_text(json.dumps(sample.values.tolist(),allow_nan=False))
print(len(spec),len(sample))
