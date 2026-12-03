# PayGuard Analytics
## Payment Failure & Revenue-Leakage Optimizer
Python · SQL · Machine Learning · Streamlit · Power BI · INR

This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.

![Executive overview](assets/screenshots/executive-overview.png)

| Revenue leakage | ML risk scoring |
|---|---|
| ![Revenue leakage](assets/screenshots/revenue-leakage.png) | ![ML risk scoring](assets/screenshots/ml-risk-scoring.png) |

![Optimization engine](assets/screenshots/optimization-engine.png)

## Project overview and business problem
A failed authorization is an operational event, not automatically lost revenue. PayGuard analyzes why payments fail and prioritizes interventions by estimated incremental business value after cost. The complete synthetic portfolio includes data engineering, relational analytics, prediction, explainability, economic simulation, tests and twelve interactive workspaces.

## Measured results
| Measure | Actual run |
|---|---:|
| Generated unique authorizations | 500,000 |
| Raw rows including injected duplicates | 501,000 |
| Clean authorizations | 499,600 |
| Failed authorizations | 95,691 |
| Total GMV | ₹159.56 Crore |
| Failed GMV | ₹36.60 Crore |
| Estimated lost revenue | ₹2.75 Crore |
| Expected recovered GMV | ₹23.57 Crore |
| Expected recovered revenue | ₹1.89 Crore |
| Intervention cost | ₹3.25 Lakh |
| Incremental net revenue | ₹1.68 Crore |
| Selected model | Logistic Regression |
| Test ROC-AUC / average precision | 0.599 / 0.264 |

Results are simulation estimates. The modest model discrimination is reported honestly; synthetic outcomes include irreducible randomness and the model excludes realized latency. High simulated recovery ROI depends strongly on assumed margin, organic recovery and action probabilities, and is not a forecast for a real business.

## Business questions
Which methods, banks, gateways, states and customer segments concentrate failures? What is the distinction between failed value and lost revenue? Which failures need customer action? Which eligible intervention has the highest expected incremental value? How do coverage, retry ceilings and costs change the trade-off?

## Architecture
Raw → Staging → Clean → Features → ML / SQL → Revenue ledger → Action optimization → Scenarios → Dashboard.
See [architecture](docs/ARCHITECTURE.md), [business rules](docs/BUSINESS_LOGIC.md), [methodology](docs/METHODOLOGY.md) and [complete dictionary](docs/DATA_DICTIONARY.md).

## Technology stack
Python 3.12, pandas, NumPy, scikit-learn, XGBoost, SHAP, SQLAlchemy, psycopg, PostgreSQL / SQLite, Parquet, Plotly, Streamlit, pytest, Jupyter and Power BI guidance. Docker Compose supports the database and application services.

## Data generation and model
The default is 500,000 authorizations over 2025; configure DATASET_SIZE or config/config.yaml. Seed 42 produces a nonuniform Indian payment portfolio with UPI, cards, Net Banking, Wallet, EMI and BNPL. Amounts follow a long-tailed mixture. Customer profiles persist across events and prior histories are updated chronologically. Fraud, latency, payment channel, amount, hour and history interact in a probabilistic failure generator. No real payment or personal information is used.

## Data pipeline
Raw includes about 1.09% null cells, 0.20% duplicate rows, invalid methods, impossible amounts, date anomalies and latency outliers. Cleaning removes 1,000 duplicate rows, quarantines 400 invalid authorizations, labels unknown categories and caps diagnostic latency outliers. Intermediate Parquet, a quality report and quarantine records are retained. Customer history reflects the pristine event stream as known at authorization, even if a corrupted export row is subsequently quarantined.

## SQL analytics
Nine normalized tables have primary and foreign keys, indexes and declared NUMERIC money fields. Forty-six portable business queries use joins, CTEs, CASE, HAVING, rolling windows, ROW_NUMBER, RANK, DENSE_RANK, LAG and LEAD. PostgreSQL adds a percentile query. Every portable query is executed by the pipeline; see reports/sql_validation.csv. SQLite uses the exact paise ledger to preserve monetary integrity because NUMERIC affinity is not fixed-decimal storage.

## Machine learning
Logistic Regression, Random Forest and XGBoost use the first 70% / next 15% / last 15% chronological split. At most 150,000 training rows are sampled for local efficiency. Validation average precision selects the model; validation F1 selects its threshold. Test results include all requested classification metrics, confusion matrices, Brier loss and calibration curves. See reports/model_metrics.csv and reports/model_split.json. TreeSHAP explains XGBoost, permutation importance explains the selected model, and an interactive single-transaction form exposes actual local prediction sensitivity. Risk scores are probabilities, not certainty.

## Revenue leakage methodology
Failed GMV is the failed authorization amount. At-risk GMV subtracts assumed organic recovery; estimated lost revenue applies the configured 8% revenue margin. Action recovery estimates use category, history, amount, method, bank, hour and gateway assumptions. Exact integer paise plus Decimal rounding prevents drift in the economic ledger. Recovered GMV, recovered revenue and incremental net revenue are displayed separately.

## Optimization engine and scenario simulator
Seven actions are compared: NO_ACTION, RETRY_NOW, RETRY_LATER, CHANGE_GATEWAY, CHANGE_PAYMENT_METHOD, CUSTOMER_NOTIFICATION and MANUAL_REVIEW. Fraud, customer-action requirements, minimum routing volume and retry caps constrain eligibility. Choose maximum positive incremental net revenue. Scenario shares are applied to eligible candidate pools, deduplicated to one action per transaction. Conservative, balanced, aggressive, gateway and combined presets expose trade-offs without declaring a universal best strategy.

## Dashboard
Run Streamlit and use the sidebar to explore Executive Overview, Transaction Performance, Payment Failure Intelligence, Revenue Leakage, ML Risk Scoring, Recovery Opportunities, Optimization Engine, Scenario Simulator, Customer Analytics, Gateway Analytics, Bank Analytics and Transaction Explorer. Date, payment-method, gateway and evaluation-partition filters apply consistently. CSV exports preserve numeric amounts and label paise fields.

## Business insights
Read [automatically computed insights](reports/business_insights.md), [resume bullets](reports/resume_bullets.md), and [60 interview questions](docs/INTERVIEW_GUIDE.md). All numerical claims come from the actual run.

## How to install and run
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux instead:
# source .venv/bin/activate
python -m pip install -r requirements.txt
python run_pipeline.py
python -m pytest -q
python -m streamlit run app.py
```
Open http://localhost:8501. The full-delivery archive already contains generated data and models, so Streamlit can open immediately after dependencies are installed. Regenerate when changing assumptions. Allow several minutes and sufficient memory; 8 GB RAM is a practical local target. Start with DATASET_SIZE=250000 if needed, while keeping the default run at 500000.

## Database setup
SQLite is automatic when no PostgreSQL configuration exists. For PostgreSQL create a dedicated empty database and user, copy .env.example to .env, then set DATABASE_URL to `postgresql+psycopg://USER:PASSWORD@HOST:5432/payguard`, or set POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER and POSTGRES_PASSWORD. URL-encode credentials when using a URL. The pipeline creates the schema and transactionally refreshes generated project tables. Never point it at an unrelated database.

## Docker setup
```bash
# Copy .env.example to .env and set a nonempty POSTGRES_PASSWORD locally.
docker compose up --build
```
Compose runs PostgreSQL 16, waits for readiness, generates data and starts Streamlit on port 8501. No real credentials are included. Docker and PostgreSQL server execution were unavailable in the delivery environment; their configuration is provided but runtime verification remains outstanding.

## Testing and verification
`python -m pytest -q` checks data generation, temporal histories, cleansing, exact money, recovery bounds, risk bands, optimizer constraints, scenario deduplication, SQLite foreign keys and roundtrip totals, all twelve Streamlit workspaces and interactive controls. Full pipeline execution, SQL query execution, model serialization and executed notebooks are additional checks. See reports/test_results.xml, reports/test_run.txt and docs/VALIDATION.md for actual outcomes.

## Power BI
Run `python powerbi/export.py`; follow [Power BI guide](powerbi/POWERBI_GUIDE.md) to import the seven star-schema tables and define the supplied DAX measures. No unvalidated PBIX is included.

## Screenshots and visual outputs
The executed EDA figure is [reports/eda.png](reports/eda.png). Browser screenshots are included only when successfully captured; see assets/screenshots/README.md for validation scope.

## GitHub
```bash
git init
git add .
git commit -m "Build PayGuard synthetic payment analytics platform"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/payment-failure-revenue-optimizer.git
git push -u origin main
```
Create an empty repository in your GitHub account first. .gitignore excludes generated full datasets, models, logs, credentials and local environments; the sample, reports, notebooks and code remain portfolio-ready. Rebuild full artifacts from the documented pipeline. No repository has been published from this session.

## Limitations
Synthetic recovery probabilities are assumption-based, not learned or causal. Model discrimination is modest. Full-year analysis is retrospective; test-period scenarios provide a forward temporal simulation. One authorization is not a unique order; complete retry chains and settlement reconciliation are absent. Processing/gateway fees are descriptive while intervention costs are modeled separately. No real payment execution, production authentication, access controls or provider performance claims are implemented. Power BI guide and Docker/PostgreSQL configurations require local platform validation.

## Future improvements
Randomized intervention holdouts, learned action-specific recovery, margin by merchant, budget-constrained allocation, calibrated probabilities when validated, time-varying degradation tests, order/attempt linkage, idempotency, settlement reconciliation, consent controls and production authentication.

## Author
Sanjay Rajan — portfolio project. MIT License.
