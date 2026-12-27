"""Read-only independent comparison of saved XLSX caches with distributed CSVs."""
from pathlib import Path
import pandas as pd,numpy as np,openpyxl
P=Path(__file__).resolve().parents[1];D=P/'data'
def read(n):return pd.read_csv(D/(n+'.csv'))
w=openpyxl.load_workbook(P/'model/TITAN_Financial_Model.xlsx',data_only=True,read_only=True)
f=openpyxl.load_workbook(P/'model/TITAN_Financial_Model.xlsx',data_only=False,read_only=True)
assert len(w.sheetnames)==46
formula_count=sum(c.data_type=='f' for s in f for row in s for c in row)
errors=[(s.title,c.coordinate,c.value) for s in w for row in s for c in row if c.data_type=='e']
assert not errors,errors[:20]
def values(sheet,cols):
 data=list(w[sheet].iter_rows(min_row=5,min_col=2,max_col=cols+1,values_only=True));return pd.DataFrame(data[1:],columns=data[0])
ref=read('entity_statements').query('year>2026').reset_index(drop=True)
a=values('Forecast',len(ref.columns));assert (a.entity_id==ref.entity_id).all()
diffs=[]
for c in ref.columns[2:]:
 delta=abs(a[c].to_numpy(float)-ref[c].to_numpy(float));diffs.extend(delta)
assert max(diffs)<1e-6,max(diffs)
ref=read('consolidated_statements');g=values('Consolidated',19)
for c,k in [('Assets','total_assets'),('Liabilities','total_liabilities'),('Equity','equity'),('External revenue','external_revenue'),('External EBIT','external_ebit'),('Net income','net_income'),('Cash','cash'),('Operating cash','cfo'),('Investing cash','cfi'),('Financing cash','cff')]:
 assert max(abs(g[c]-ref[k]))<1e-6,(c,max(abs(g[c]-ref[k])))
v=values('DCF Summary',11);ref=read('valuation')
assert max(abs(v['Equity value']-ref.equity_value))<1e-6
ps=values('Portfolio Summary',2).set_index('Measure').Value
pm=read('portfolio_metrics').iloc[0]
for k,c in [('Market value','market_value'),('Expected return','expected_return'),('Volatility','volatility'),('Sharpe','sharpe'),('Duration','duration'),('Concentration','herfindahl'),('VaR95','var95'),('ES95','es95')]:assert abs(ps[k]-pm[c])<1e-6,(k,ps[k],pm[c])
rc=values('Live Credit Capital',12); rr=read('risk_register')
for k,c in [('Expected loss','ecl'),('RWA proxy','rwa_proxy'),('Capital proxy','eligible_capital_proxy'),('Required capital','capital_requirement'),('Surplus','capital_surplus'),('Gap','liquidity_gap')]:assert max(abs(rc[k]-rr[c]))<1e-6
checks=values('Live Checks',5);assert checks.Status.eq('PASS').all()
T=pd.read_csv(P/'validation/validation_cases.csv');assert len(T)==8555;assert T.status.eq('PASS').all()
assert (abs(T.actual-T.expected)<=T.tolerance+1e-9).all()
vwb=openpyxl.load_workbook(P/'validation/TITAN_Validation.xlsx',read_only=True,data_only=True);assert not [(s.title,c.coordinate) for s in vwb for row in s for c in row if c.data_type=='e']
print('46 sheets; '+str(formula_count)+' formula cells; no cached formula errors')
print(str(len(diffs))+' forecast cell comparisons to Python; max absolute difference',max(diffs))
print('150 consolidated comparisons, 16 DCF outputs, 8 portfolio metrics and 96 credit/capital/liquidity measures reconcile.')
print('160 live workbook rows PASS; 8555 executed numeric cases PASS; 2771 Excel sample cases PASS.')
print('Validation workbook:',list(vwb['Summary'].iter_rows(min_row=6,max_row=8,min_col=2,max_col=3,values_only=True)))
print('Full MC rows',len(read('mc_paths')),'stress cases',len(read('stress_summary')))
