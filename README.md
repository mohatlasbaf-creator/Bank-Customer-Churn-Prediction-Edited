# Bank Customer Churn Dashboard

Executive dashboard based on the supplied Bank Customer Churn Prediction CSV, Dashboard Design Field Guide and session1_attrition_dashboard example.

## Run locally
Use 64-bit Python 3.11 or 3.12. Open a terminal in this folder:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://localhost:8501 if the browser does not open automatically.

The CSV is included. Keep it alongside app.py. All filters recalculate the KPI cards and charts. Empty filter selections mean all values. Segment minimum and status filters affect only the detail table. Default churn target (15%) is illustrative, not a real bank target. No dates, revenue, currency or predictive scores are available. Balance is not revenue lost. The dashboard displays aggregate data only.

## Design decisions
Question-led title, five KPI cards, one full-width primary chart, two supporting rate charts, an adjustable age-band churn chart and a prioritized segment table. Blue for emphasis, grey for context; green/amber/red only for benchmark status. Shared zero-based rate scale, direct labels, counts in hover, no fabricated timeline. 

## Version 2
Country chart switches between churn rate and churned customer count. Age groups default to six and can be set from 2 to 20; bands span the full dataset age range and stay fixed when filters change. Click the question mark on Churned balance for its definition.

## V3 changes
Country metric includes churned balance. Retention KPI is replaced with high-risk retained customer count, using an editable strict probability threshold (default 60%). The risk histogram follows the same threshold and filters. Risk scores use five-fold out-of-fold gradient boosting; no future validation or calibration is available. Model metrics are displayed in the dashboard. Scores are exploratory, not operational credit or retention decisions.
