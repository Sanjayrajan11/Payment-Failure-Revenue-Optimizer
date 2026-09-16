# Validation record

This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.

| Check | Result |
|---|---|
| Full default pipeline | Executed successfully with 500,000 generated authorizations |
| Clean dataset | 499,600 rows; 400 quarantined; 1,000 duplicate raw rows removed |
| SQLite | Loaded nine normalized tables; foreign keys enabled; snapshot integrity check passed |
| Portable SQL | 46 queries executed successfully |
| ML | Three models fitted, validation-selected, held-out metrics saved and model reloaded by app |
| Explanation | Actual permutation importance, TreeSHAP and individual selected-model sensitivity |
| Core/UI tests | 57 passed; 0 failures; 0 errors |
| Dashboard | All twelve workspaces exercised with Streamlit AppTest; risk form, filters, search and scenario button tested |
| HTTP server | Streamlit launched; /_stcore/health returned ok; root HTML served |
| Downloads | CSV serialization and download widgets exercised by page tests; physical browser click/download not verified |
| Notebooks | All four notebooks' Python cells executed in-process and outputs retained; network kernel unavailable |
| EDA image | Generated from actual data and visually reviewed |
| Python static checks | Ruff unused-name checks pass; source formatted |
| PostgreSQL | SQLAlchemy PostgreSQL DDL generated; live server unavailable, runtime not verified |
| PostgreSQL percentile SQL | Included; requires PostgreSQL and not executed in SQLite |
| Docker | Docker binary unavailable; Compose runtime not verified |
| Power BI | Exported seven star-schema CSVs and supplied DAX guide; Power BI Desktop not available |
| Browser screenshots | Chromium download timed out; no invented screenshots supplied |

The environment initially exposed a Boolean PSI issue, a SQLite rebuild-integrity issue and a process-worker inspection issue. Final code casts PSI inputs to numeric, publishes integrity-checked SQLite snapshots atomically and runs small permutation-importance workloads in one process. Exact-money, retry, fraud and scenario regression tests cover the relevant contracts. This is a validated local portfolio simulation, not a production payments deployment or a claim that every external platform integration was exercised.
