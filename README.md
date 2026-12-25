# Zippto Night Owl

**India AI Open | Round 2 | Data Analyst (Gen AI) — Build**

An analytical investigation of whether midnight-to-4 AM grocery delivery creates profitable demand after discounts, refunds, delivery and operating costs.

- **Live dashboard:** https://zippto-night-owl-rajesh.streamlit.app/
- **Analytical report and CFO memo:** [reports/Zippto_Night_Owl_Report.pdf](reports/Zippto_Night_Owl_Report.pdf)
- **Official answers and SQL:** [reports/official_questions/official_answers.md](reports/official_questions/official_answers.md)

## Executive findings

| Metric | Result |
| --- | ---: |
| Raw order records | 340,249 |
| Clean delivered orders (16 weeks) | 316,981 |
| Post-launch night orders | 29,343 |
| Night share of post-launch delivered orders | 16.89% |
| Night contribution margin | −₹714,893.05 |
| Night contribution per order | −₹24.36 |
| Day contribution per order | ₹94.88 |
| Night repeat rate | 85.72% |
| Free-delivery frequency lift | +14.85% |
| Treatment effect on margin per assigned user | −₹19.43 (95% CI: −₹20.81 to −₹18.05) |
| Four-week night demand forecast | 14,152 orders |

**Recommendation:** do not expand the current loss-making model. Replace the blanket free-delivery waiver with a controlled incentive test, and reassess night-store coverage and break-even demand by city.

## Definitions and methodology

- Analysis window: 3 Aug–22 Nov 2026; launch: 28 Sep 2026 at 00:00 IST.
- Night: 00:00–04:00 IST (end exclusive). Day: all remaining hours.
- Remove exact and normalized cross-system duplicates, normalize city labels and UTC timestamps, and exclude test transactions.
- Match signed refund records to original delivered orders; exclude cancellations from completed-order metrics.
- Net GMV = GMV + signed refund amount. Net revenue = 22% × (net GMV − discount) + delivery fee.
- Contribution = net revenue − rider cost − packaging − allocated night store cost. Full expected fixed cost covers 16 enabled stores × 56 nights × ₹2,300.
- Experiment customer-level outcomes include every assigned user, including users with zero night orders. The experiment readout includes confidence intervals and significance tests.
- The daytime-spillover analysis is observational. The forecast has eight train-history weeks and four rolling holdout evaluations; scenarios are not confidence intervals.

## Repository structure

```text
dashboard/app.py                    Streamlit dashboard
.streamlit/config.toml              Theme configuration
src/data_cleaning.py                Cleaning and audit
src/unit_economics.py               Order-level contribution model
src/create_database.py              DuckDB tables
src/official_business_questions.py  Official 12 answers and SQL
src/business_analysis.py            Additional operational analysis
src/experiment_analysis.py          Experiment and uncertainty
src/customer_behaviour.py           Daytime spillover analysis
src/forecasting.py                  Four-week demand forecast
src/prepare_deployment.py           Download and prepare source data
src/export_dashboard_data.py        Export optimized Parquet
reports/                            CSV results, SQL, methodology and PDF
requirements.txt                    Python dependencies
```

## Run locally

From the repository root, create and activate a virtual environment. In Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/prepare_deployment.py
python src/export_dashboard_data.py
python -m streamlit run dashboard/app.py
```

The preparation script downloads the official [v1.1 dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) when source data is missing. If downloading fails, extract the official ZIP and place its seven CSV/JSON source files inside `data/`. Raw data and generated database files are excluded from version control.

To reproduce the analysis reports after preparing the data:

```powershell
python src/create_database.py
python src/business_analysis.py
python src/official_business_questions.py
python src/experiment_analysis.py
python src/forecasting.py
python src/customer_behaviour.py
```

The dashboard has separate full-period worksheets for the break-even scenario, forecast, official answers and cohort analysis. Those reports are not affected by the operational filters.

## AI judgment and limitations

AI assisted with code suggestions, data-analysis guidance, debugging, dashboard design, deployment and documentation. Local checks included row reconciliation, refund matching, fixed-cost reconciliation, the official question outputs and the optimized dataset's night margin. An earlier weekly SQL grouping suggestion failed with a DuckDB BinderException; it was corrected and the analysis was rerun.

The eight-week post-launch window limits long-run conclusions. The cohort analysis is not causal, shared store costs complicate causal interpretation of group margin, and allocated overhead may differ from avoidable cash cost. The optional ask-the-data chat was not implemented.

**Author:** P. Rajesh Kumar
