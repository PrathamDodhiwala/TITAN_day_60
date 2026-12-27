# TITAN — Day 60 / 60

[![Watch the demo](media/poster.jpg)](media/demo.mp4)

▶ **[Watch the demo video](media/demo.mp4)**
![Screenshot 1](media/screenshot-1.png)
![Screenshot 2](media/screenshot-2.png)
![Screenshot 3](media/screenshot-3.png)
![Screenshot 4](media/screenshot-4.png)
![Screenshot 5](media/screenshot-5.png)
![Screenshot 6](media/screenshot-6.png)

Integrated Financial Intelligence & Enterprise Decision Operating System

## Start on Windows
1. Extract the complete TITAN folder from the ZIP. Do not run inside the archive.
2. Double-click START_TITAN.bat. It checks Python dependencies and installs missing ones.
3. The browser opens automatically at http://127.0.0.1:8060/ when the server is ready.
4. Leave the terminal open while using the app. Press Ctrl+C to stop the local server.

Manual PowerShell, from the extracted folder:
```powershell
py -3 -m pip install -r requirements.txt
py -3 app.py
```
If port 8060 is occupied, use `py -3 app.py --port 8160`. The launcher refuses to open the wrong project if the requested port is occupied. No credentials or APIs required. Python 3.10–3.12 recommended; server binds to loopback only.

## Ten workspaces
- **Command centre:** live composite health, baseline consolidated metrics, forecast trajectory, entity mosaic.
- **Group accounts:** select an entity/group and fiscal year. Review financial statements, consolidation eliminations, cash roll and debt maturity ladder.
- **Valuation:** baseline DCF, live discount/terminal growth sensitivity, transaction scenarios.
- **Portfolio:** eight sleeves, risk contribution, market prices and fire-sale results, correlation matrix.
- **Risk register:** base expected credit loss, exposures and live liquidity/capital shortfalls.
- **Network:** interactive directed clearing network, entity inspector, nominal vs realised intercompany repayments.
- **Stress lab:** 42 presets, nine adjustable absolute drivers, targeted entity credit loss, group earnings/equity bridge, reverse stress frontier.
- **Monte Carlo:** live 100–30,000 path correlated simulation and selectable histogram, tail quantiles, entity default frequency.
- **Capital lab:** 288 grid candidates, 3 objectives, configurable budget/reserve and same active stress assumptions. Source S40 grid shown until live evaluation.
- **Assurance:** application replay results and original validation groups.

The top scenario selector recomputes the live clearing state; it is shared by all stress-sensitive views. Export view downloads that workspace's main report as CSV. The historical/projected financial statements are baseline, not stress-adjusted statements. DCF sensitivity is independent of the single-year stress valuation proxy. Monte Carlo uses the baseline portfolio and independent stochastic inputs; it does not inherit deterministic custom shocks. Original reverse-stress grid and M&A entries are clearly identified as reference material.

## Model contract
Original financial deliverables are byte-for-byte preserved under finance/. The adapter loads the original model's computation definitions and base initialization without running its file-writing jobs. No source data are overwritten. All 16 entities are fictional; currency is SCU billions. FY2022–26 are synthetic historical values and FY2027–36 baseline projections, not actual forecasts. FY2027 stress uses FY2026 base balance sheets and next-year earnings. The group loss excludes double counting of internal credit losses. The stylised capital allocation and financial model are educational; no statutory regulatory compliance or investment recommendation.

## Validation
- 8,555 original supplied reference validations: all passed.
- 1,166,326 application replay comparisons: all passed within numeric tolerance, including all 30,000 paths, default flags, correlated drivers, 42 stress cases, reverse stress, valuation, accounting and 288 allocation candidates.
- API smoke tests: severe/custom scenarios, local DCF shifts, budget constraints, deterministic seeded simulation and invalid inputs.
- JavaScript template and canvas harness: all ten workspaces rendered. The real browser executable was unavailable in the build environment, so visual browser layout and Windows launch behavior were not independently tested.

```powershell
py -3 verify.py
# Run the app from one terminal, then in another:
py -3 smoke_test.py
```
Optional JavaScript harness: save the /api/initial response to a local JSON file and run `node ui_test.js <path-to-json>`.
Check validation details in application_validation.csv and original reports under finance/validation.
