# Duka Sales and Agent Data Cleanup

PLP Data Analytics, Week 3 assignment. Two engagements for a Nairobi analytics consultancy.

## Engagements

**1. Duka Electronics (half-year sales review).** Exploration of 1,000 orders from January to June 2026: branch and product rankings, weekend against weekday orders, best and worst months, a Premium online export and an Excel reconciliation (SUMIFS, XLOOKUP, PivotTable).

**2. Mobile money agent network (audit and cleanup).** Audit and cleaning of an unreliable transaction extract, a merge with the agent register, county and weekly summaries, and a Data Quality Report.

## Agent data: before and after

| | Rows |
|---|---|
| Raw extract | 612 |
| Clean data | 600 |

12 duplicate transactions were removed. 20 missing amounts were imputed and flagged, 40 outliers were flagged, and 7 transactions with an unknown agent were kept.

## Duka Executive Summary

- Duka Electronics earned **KES 71,792,500** from **1,000 orders** between 1 January and 29 June 2026.
- Nairobi is the largest branch with **KES 26,106,100 (36.4% of revenue)**, about 1.9 times second-placed Mombasa (KES 14,003,700).
- Laptops brought in **57.9% of revenue (KES 41,535,000)**, although Tablets sold more units (691 against 639).
- April was the best month (**KES 13,518,300**) and June the worst (KES 10,903,400), so April was **24.0% higher** than June.
- Average order value was almost identical on weekends (**KES 71,972**) and weekdays (KES 71,724), a difference of only 0.3%.

## How to run

```bash
pip install -r requirements.txt
python generate_data.py        # writes duka_sales.csv, agents.csv, agent_transactions.csv
```

Then open each notebook in Jupyter and choose **Restart and Run All**:

- `duka_sales_exploration.ipynb`
- `agent_cleanup.ipynb` (imports `cleaning_pipeline.py`)

**Google Colab:** upload a notebook, then upload `generate_data.py` to the Files panel, plus `excel/duka_branch_summary.xlsx` (Duka notebook) or `cleaning_pipeline.py` (agent notebook). Choose **Runtime > Restart session and run all**.

## Files

| Path | Contents |
|---|---|
| `generate_data.py` | Both dataset generators |
| `duka_sales_exploration.ipynb` | Engagement 1 |
| `excel/duka_branch_summary.xlsx` | Spreadsheet task |
| `outputs/premium_online_coast_capital.csv` | Premium online orders, Nairobi and Mombasa |
| `cleaning_pipeline.py` | `clean_agent_data(txns, agents)` |
| `agent_cleanup.ipynb` | Engagement 2 |
| `outputs/agent_transactions_clean.csv` | Clean transactions |

Raw generated CSVs are not committed.
