"""Additional funding, business decision and schema datasets built from the reference outputs."""
from pathlib import Path
import pandas as pd,numpy as np
P=Path(__file__).resolve().parents[1];D=P/'data'
read=lambda n:pd.read_csv(D/(n+'.csv'))
f=read('entity_statements');m=read('entity_master');o=read('opening_balances');g=read('consolidated_statements')
fund=f[['entity_id','year','external_debt','delta_debt','external_interest']].copy()
fund['opening_debt']=fund.external_debt-fund.delta_debt
fund['scheduled_repayment']=fund.opening_debt*.20
fund['gross_issuance']=fund.scheduled_repayment+fund.delta_debt
fund['closing_debt']=fund.opening_debt+fund.gross_issuance-fund.scheduled_repayment
fund['funding_residual']=fund.closing_debt-fund.external_debt
fund.to_csv(D/'funding_schedule.csv',index=False,float_format='%.12g')
b=f[f.year==2026];ladder=pd.DataFrame([(r.entity_id,y,r.external_debt*.20) for _,r in b.iterrows() for y in range(2027,2032)],columns=['entity_id','maturity_year','principal_due']);ladder.to_csv(D/'debt_maturity_ladder.csv',index=False,float_format='%.12g')
# Distinct consolidated financial ratio outputs, weighted not average of legal entity ratios.
grp=g[['year','total_assets','equity','net_income','external_revenue','external_ebit','external_interest','cash','external_debt']].copy()
grp['net_margin']=grp.net_income/grp.external_revenue;grp['roa_ending']=grp.net_income/grp.total_assets;grp['roe_ending']=grp.net_income/grp.equity;grp['external_debt_equity']=grp.external_debt/grp.equity;grp['interest_coverage']=grp.external_ebit/grp.external_interest
grp.to_csv(D/'group_ratios.csv',index=False,float_format='%.12g')
# Segment rollups at 2026: before parent investment elimination; explain not consolidated.
seg=b.merge(m[['entity_id','sector']],on='entity_id').groupby('sector').agg(revenue=('external_revenue','sum'),net_income=('net_income','sum'),legal_assets=('total_assets','sum'),legal_equity=('equity','sum'),cash=('cash','sum')).reset_index()
seg.to_csv(D/'sector_results.csv',index=False,float_format='%.12g')
# machine-readable metadata and data dictionary. descriptions from explicit units/horizon.
keynames={'entity_id':'Stable legal entity key; joins entity_master.','scenario_id':'Stable deterministic scenario key, S00 = base.','path_id':'1-indexed simulation path key; joins MC files.','year':'Calendar fiscal year end.','row_id':'Row label, corresponding matrix columns share same keys.','asset_class':'Synthetic common funded asset sleeve.','period_type':'Synthetic historical or projection label.','name':'Fictional entity or scenario label.','owner':'Owner legal entity key or EXTERNAL.','ownership':'Fraction of controlled entity directly owned by parent; parent has external shareholders.','financial_entity':'1 = financial business valued by FCFE, 0 = non-financial FCFF.','insurance_entity':'1 = insurer, 0 otherwise.','equity':'Accounting residual, legal or consolidated as specified by file.','signed_equity':'Available resources minus nominal liabilities, can be negative.','economic_loss':'Direct credit/market/extra losses plus incremental fire-sale loss; excludes payment redistribution.','capital_shortfall':'Positive deficit versus illustrative risk-weighted capital floor.','liquidity_gap':'Unfunded near-term liquidity requirement after resources and forced sales.','default':'1 if payment shortfall exceeds 1e-6 SCU bn.','distressed':'1 if group equity <8% of opening assets, at least four defaults, or liquidity gap >100 SCU bn.','terminal_price':'Endogenous asset price as fraction of par.','initial_haircut':'Scenario exogenous fraction of par impaired.','pd':'Synthetic one-year probability of default, decimal.','lgd':'Synthetic loss given default, decimal.','ead':'Exposure at default, proxied by gross receivables.','rwa_proxy':'Illustrative weighted assets, not regulatory RWA.','seed':'NumPy pseudorandom seed.','es95':'Average upper-tail loss at 95% threshold.','upper_es99':'Mean value above or equal to 99th percentile for named metric; not always a loss metric.','valuation':'Valuation estimate, not observable market price.','method':'FCFE for financial entities; FCFF for others.','t':'Years from valuation date.','feasible':'1 when budget, minimum retained reserve and parent cash constraint are satisfied.','strategic_npv_proxy':'Assumed future opportunity value per allocated capital; not DCF of a specific project.','risk_utility':'Avoided external shortfall + avoided liquidity gap minus 20% proxy use cost.','blended_score':'Risk utility plus strategic NPV proxy.','cash_use':'Allocation budget spent; reduces parent liquid resources.','revenue_shock':'Relative 2027 earnings sensitivity driver, not percentage point growth.','rate_shift':'Annual interest-rate shift in decimal.','credit_loss':'Incremental external receivables impairment fraction.','market_haircut':'Common asset exogenous market decline fraction.','runoff':'Fraction of additional callable funding withdrawn.','fx_depreciation':'Fractional FX depreciation applied to unhedged proxy.','capital_transfer':'Internal parent-to-subsidiary support, not new external equity.','liquidity_transfer':'Internal emergency funding, not external capital.','override_index':'Zero-based entity index; -1 means no override.'}
rates={'ownership','base_growth','opex_ratio','tax_rate','debt_rate','cost_equity','terminal_growth','pd','lgd','risk_weight','capital_floor','fx_exposure_share','revenue_growth','rec_growth','securities_growth','deposits_growth','trade_growth','capex_pct_revenue','depr_pct_open_ppe','debt_growth','dividend_payout','rate','net_margin','roe','roa','roic','debt_equity','cash_ratio','interest_coverage','wacc','discount_rate','terminal_growth','discount_shift','growth_shift','weight','expected_return','volatility','vol_contribution','sharpe','herfindahl','rate_shift','revenue_shock','credit_loss','market_haircut','runoff','fx_depreciation','operational_loss','insurance_loss','sovereign_haircut','override_credit','initial_haircut','terminal_price','sale_fraction','intensity','distress_probability','default_probability','debt_share','roa_ending','roe_ending','external_debt_equity'}
counts={'year','maturity_year','t','paths','seed','defaults','initial_defaults','secondary_defaults','iterations','path_id','override_index','default','distressed','feasible','financial_entity','insurance_entity'}
texts={'entity_id','name','sector','owner','period_type','debtor_id','creditor_id','payer_id','recipient_id','type','method','asset_class','row_id','peer_id','multiple_type','scenario_id','metric','early_warning','objective'}
rows=[]
for p in sorted(D.glob('*.csv')):
 df=pd.read_csv(p,nrows=5)
 for k in df.columns:
  unit='text/key' if k in texts or df[k].dtype=='object' else 'integer/count' if k in counts or p.stem=='mc_default_flags' else 'decimal ratio' if k in rates or 'correlation' in p.stem or 'relative_liability' in p.stem else 'decimal covariance' if 'covariance' in p.stem else 'years' if k in ['duration','duration_contribution'] else 'days' if k=='receivable_days' else 'score points' if 'score' in k else 'multiple' if k=='multiple' else 'SCU bn'
  if p.stem=='mc_quantiles' and k!='metric':unit='unit of metric named in row'
  if k=='convexity':unit='years squared'
  if k=='rate_dv01':unit='SCU bn per bp'
  if k=='clearing_residual' or k.endswith('residual'):unit='SCU bn'
  if p.stem=='portfolio_holdings' and k!='entity_id':unit='SCU bn funded position'
  desc=keynames.get(k,k.replace('_',' ').capitalize()+'. See methodology for calculation basis and period.')
  rows.append([p.name,k,str(df[k].dtype),unit,desc,'synthetic'])
pd.DataFrame(rows,columns=['dataset','field','dtype_example','unit','definition','provenance']).to_csv(P/'docs'/'Data_Dictionary.csv',index=False)
assert (fund.funding_residual.abs()<1e-7).all()
print('Funding rows',len(fund),'ladder rows',len(ladder),'dictionary',len(rows))
