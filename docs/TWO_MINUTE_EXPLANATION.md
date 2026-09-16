# Two-minute project explanation

I built PayGuard Analytics to answer a business question: when a payment fails, what should the business do next, and is the intervention worth its cost?

I generated 500,000 synthetic Indian payment authorizations across UPI, cards and other methods, with realistic transaction-value tails, customer histories and interacting failure factors. I deliberately introduced missing values, duplicates and invalid records, then built an auditable pipeline that retained 499,600 clean rows.

The normalized database supports PostgreSQL with a tested SQLite fallback and 46 executed analytical queries. I compared Logistic Regression, Random Forest and XGBoost using chronological train, validation and test windows. I excluded outcome fields and realized latency from prediction. Logistic Regression was selected on validation average precision, with held-out ROC-AUC 0.599 and PR-AUC 0.264. Those modest results are reported honestly.

The key business contribution is separating failed GMV from lost revenue. Failed GMV was ₹36.60 Crore, while margin-adjusted estimated lost revenue was ₹2.75 Crore. The optimizer compares seven actions against organic recovery, applies fraud and retry restrictions, and maximizes incremental value after intervention cost. Under explicit assumptions, it estimates ₹1.68 Crore incremental net revenue.

I exposed the analysis through twelve Streamlit workspaces, scenario controls, actual model explanations and a Power BI implementation guide. 57 tests passed. The next step would be validating recovery assumptions with randomized intervention data; none of these simulated numbers represent real bank or gateway performance.
