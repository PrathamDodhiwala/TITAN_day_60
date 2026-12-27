# TITAN — Day 60/60
Integrated Financial Intelligence & Enterprise Decision Operating System

**All data are fictional, denominated in synthetic currency units (SCU billions), with decimal ratios.** Fiscal years are calendar years; 2022–2026 synthetic history, 2027–2036 forecast, end-2026 valuation and stress measurement date. No claim of real entity or regulatory compliance.

## Start here
1. Open `model/TITAN_Financial_Model.xlsx`. Cover, Dashboard, Consolidated, Active Stress, DCF Summary, Forecast and risk tabs explain the linked model.
2. The dashboard selector (C6, 1–42) displays a stored full-engine scenario, with a live group earnings/equity/valuation bridge. Annual Drivers controls projection rows. Historical Statements are fixed source values.
3. Python reference execution: `python code/model.py`, then `python code/supplement.py`, then `python code/workbook_specs.py`. See requirements. Run from any location (paths resolve relative to script).
4. For Excel regeneration, use Node with `@oai/artifact-tool` available, invoking `node code/build_workbooks.mjs /absolute/path/to/package`; the included XLSX works without Node. Excel recalculates base projection, DCF, risk and portfolio measures. Nonlinear clearing, stress, Monte Carlo, sensitivity grids and intervention grids are **stored Python results**; run reference engine to refresh. Changing an Excel input does not feed Python automatically.
5. For verification see `validation/validation_cases.csv`, the separate workbook sample and verification report. For implementation consult `docs/Technical_Handoff.md` and `docs/Financial_Methodology.md`.

## Package contract
- 16 legal entities, one wholly owning parent, six operating sector types plus holding; 15 annual periods, 240 explicitly reconciled entity statements.
- 48 directed internal debt exposures, 15 internal service fees; external liabilities separated.
- 42 stress presets (including base), 101 reverse-stress grid points, 30,000 full correlated path results, 288 allocation candidates (78 feasible).
- Spreadsheet model 46 meaningful tabs. 8,555 executed numerical validations; the validation workbook is a stratified 2,771-case sample; the CSV includes all executed checks.
- Portfolio contains eight asset sleeves, including funded derivatives/FX proxies, linked to legal-entity securities balances; no implied leverage.
- All CSVs are UTF-8 with header, full numeric precision to 12 significant digits. Blank results in infeasible optimisation rows are unavailable, not zero. IDs must remain strings.

No live securities data, regulated capital calculation, statutory financial statements, actual forecasts or investment recommendations. Read limitations before using the model.
