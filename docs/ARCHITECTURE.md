# Architecture
This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.

```mermaid
flowchart TD
 A[Seeded synthetic authorizations] --> B[Raw and staging Parquet]
 B --> C[Quality checks and quarantine]
 C --> D[Clean data and prior-only features]
 D --> E[Chronological ML evaluation]
 D --> F[Normalized SQL database]
 E --> G[Action-specific recovery simulation]
 G --> H[Exact paise economics]
 H --> I[Constrained action selection]
 I --> J[Scenario allocation]
 F --> K[SQL analytics and reports]
 J --> L[Streamlit and Power BI exports]
 K --> L
```

## Component boundaries
`src/data_generation` owns stochastic simulation and immutable customer profiles. `data_cleaning` owns corruption detection and quarantine. `features` owns the pre-authorization allowlist and derived dates. `ml` owns model selection, held-out metrics, sensitivity, TreeSHAP and monitoring. `optimization` evaluates seven potential actions; `revenue` builds an exact integer-paise ledger; `simulation` allocates each transaction at most once. `database` defines portable normalized tables, foreign keys and indexes. `analytics` executes SQL and creates evidence-derived reports. `dashboard` renders twelve workspaces.

## Storage and grain
One transaction is one observed payment authorization. The retry count records earlier attempts from a simulated external history; the dataset does not include all previous attempts for an order. Thus payment_attempts has one observed attempt per transaction. Never sum these rows as unique orders. Customer history is computed before the current authorization from the pristine chronological event stream; quarantining a later copy does not rewrite the customer history known at authorization.

The nine normalized SQL tables are customers, transactions, payment_attempts, banks, gateways, merchants, failure_reasons, transaction_features and optimization_recommendations. The analytics_transactions view joins dimensions without multiplying rows. PostgreSQL uses NUMERIC(16,2); SQLite declares NUMERIC but cannot guarantee decimal storage, so integer amount_paise and the Parquet paise ledger are authoritative. Foreign keys are enabled on SQLite connections. SQLite rebuilds a validated temporary snapshot and atomically publishes it. PostgreSQL replaces table contents in one transaction. Rebuilds intentionally replace this project's generated tables: use a dedicated database.

## Time boundaries
Training is the first 70% of chronological data; validation the next 15%; test the last 15%. Up to 150,000 training rows are deterministically sampled from the training window. Validation chooses algorithm and F1 threshold; no test feedback selects models. Gateway route estimates use the first 70% only. Full-year optimization is a retrospective exposure estimate; test-period scenarios are forward holdout simulations. No randomized treatment outcomes exist.

## Operations
Environment overrides support PostgreSQL, data and model paths. All application paths resolve from the repository, never a developer's absolute directory. Logs record each stage and exceptions. Raw, clean, feature and analytics Parquet retain audit boundaries. Docker starts PostgreSQL, waits for health, then runs the pipeline and dashboard. No payment network calls, stored card data, payment initiation, authentication or actual routing occur.
