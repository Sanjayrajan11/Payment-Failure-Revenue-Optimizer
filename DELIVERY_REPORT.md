# PayGuard Analytics — delivery report

## A. Project status
Built and executed as a portfolio simulation. 57 automated tests passed. PostgreSQL server, Docker, Power BI Desktop and browser screenshot validation were unavailable; they are not claimed as verified.

## B. Final architecture
Raw → Staging → Clean → Features → SQL/ML → Exact paise ledger → Recovery simulation → Constrained optimization → Scenarios → Streamlit/Power BI. See docs/ARCHITECTURE.md.

## C. Dataset summary
500,000 generated authorizations, 501,000 raw rows including duplicates, 499,600 clean rows. Seed 42; 2025 observations; seven payment methods, fourteen bank labels and five gateway labels. Unknown categories represent introduced missingness.

## D. Model performance
| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 0.5283 | 0.2345 | 0.6305 | 0.3419 | 0.5990 | 0.2645 | 0.1533 |
| Random Forest | 0.4858 | 0.2292 | 0.6966 | 0.3449 | 0.5965 | 0.2618 | 0.1538 |
| XGBoost | 0.5296 | 0.2348 | 0.6287 | 0.3419 | 0.5995 | 0.2659 | 0.1532 |

Selected: Logistic Regression on validation average precision. Temporal split 70/15/15; training sample capped at 150,000. Realized latency and outcome fields are excluded. Results are modest and should not be described as production-grade prediction.

## E. Revenue leakage summary
| Metric | INR |
|---|---:|
| Total GMV | ₹1,59,55,74,999.49 |
| Failed GMV | ₹36,60,42,851.37 |
| At-risk GMV | ₹34,40,80,290.15 |
| Estimated lost revenue | ₹2,75,26,421.97 |
| Expected recovered GMV | ₹23,56,51,201.13 |
| Expected recovered revenue | ₹1,88,52,094.88 |

## F. Optimization results
Estimated intervention cost: ₹3,24,588.00. Incremental net revenue: ₹1,67,70,502.50. Modeled net ROI: 51.67×. These values depend on assumed 8% margin, 6% organic recovery, and action-specific recovery assumptions. The test-period combined scenario targets 3,712 transactions and estimates ₹2,82,70,001.97 recovered GMV with ₹12,945.50 cost and ₹20,52,092.44 incremental net revenue. No preset is claimed universally best.

## G. File structure
The complete archive contains all source, raw/staging/processed data, SQLite snapshot, fitted models, reports, executed notebooks, Power BI exports, tests and documentation. The source archive excludes regenerable full data, fitted models, logs and full Power BI exports. See docs/FILE_STRUCTURE.md for every delivered path.

## H. How to run
Extract an archive and open a terminal inside payment-failure-revenue-optimizer. Use Python 3.12.
```bash
python -m venv .venv
# Activate .venv using your operating system's command from README.md.
python -m pip install -r requirements.txt
python run_pipeline.py
python -m pytest -q
```
SQLite requires no setup. For PostgreSQL, set DATABASE_URL or POSTGRES_* variables in a local .env; use a dedicated database. Schema creation and loading are automatic. Docker instructions are in README.md.

## I. How to open the dashboard
```bash
python -m streamlit run app.py
```
Open http://localhost:8501. The complete archive already includes data and models. Use the sidebar for twelve views and filters. Risk scoring, recovery queues, scenario allocation and CSV exports are included.

## J. How to push to GitHub
Create an empty repository in your account, then run:
```bash
git init
git add .
git commit -m "Build PayGuard Analytics"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/payment-failure-revenue-optimizer.git
git push -u origin main
```
No GitHub publication has been performed. .gitignore excludes credentials and large regenerable outputs.

## K. Resume bullets
- Built PayGuard Analytics using Python, SQL and Streamlit to process 499,600 synthetic Indian payment authorizations and quantify ₹2.75 Crore of estimated margin-adjusted revenue exposure.
- Compared three leakage-safe classifiers; selected Logistic Regression on validation PR-AUC, achieving test ROC-AUC 0.599 and PR-AUC 0.264.
- Implemented constrained recovery optimization estimating ₹23.57 Crore recoverable GMV and ₹1.68 Crore incremental net revenue under explicit simulation assumptions.


## L. Interview two-minute explanation
I built PayGuard Analytics to answer a business question: when a payment fails, what should the business do next, and is the intervention worth its cost?

I generated 500,000 synthetic Indian payment authorizations across UPI, cards and other methods, with realistic transaction-value tails, customer histories and interacting failure factors. I deliberately introduced missing values, duplicates and invalid records, then built an auditable pipeline that retained 499,600 clean rows.

The normalized database supports PostgreSQL with a tested SQLite fallback and 46 executed analytical queries. I compared Logistic Regression, Random Forest and XGBoost using chronological train, validation and test windows. I excluded outcome fields and realized latency from prediction. Logistic Regression was selected on validation average precision, with held-out ROC-AUC 0.599 and PR-AUC 0.264. Those modest results are reported honestly.

The key business contribution is separating failed GMV from lost revenue. Failed GMV was ₹36.60 Crore, while margin-adjusted estimated lost revenue was ₹2.75 Crore. The optimizer compares seven actions against organic recovery, applies fraud and retry restrictions, and maximizes incremental value after intervention cost. Under explicit assumptions, it estimates ₹1.68 Crore incremental net revenue.

I exposed the analysis through twelve Streamlit workspaces, scenario controls, actual model explanations and a Power BI implementation guide. 57 tests passed. The next step would be validating recovery assumptions with randomized intervention data; none of these simulated numbers represent real bank or gateway performance.

## M. Known limitations
Synthetic, assumption-based recovery; modest prediction performance; no causal treatment estimates; no real payment execution; one observed authorization per row rather than complete order-level retry chains. Full-year optimization is retrospective, while scenario presets use the future test period. PostgreSQL/Docker/Power BI runtime and browser screenshots remain unverified. See docs/VALIDATION.md.

## N. Future enhancements
Randomized recovery experiments, learned intervention effects, merchant-specific margins, budget-constrained optimization, calibration validation, order/attempt linkage, settlement reconciliation, authentication and production monitoring.

This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.
