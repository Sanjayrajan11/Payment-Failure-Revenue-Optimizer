# Methodology and metric contract
This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.

All monetary inputs and displays are INR. Transaction values are rounded once to two decimals; exact financial calculations use integer paise plus Decimal ROUND_HALF_UP for probability and margin multiplication. Dataframe float rupee columns are convenience displays. Aggregate authoritative paise columns before formatting.

| Metric | Definition |
|---|---|
| Total GMV | Sum of all observed authorization amounts; attempts are not unique orders |
| Successful GMV | Amount of successful observed authorizations |
| Failed GMV | Amount of failed observed authorizations |
| At-risk GMV | Failed GMV multiplied row-wise by 1 minus assumed organic recovery |
| Estimated lost revenue | At-risk GMV multiplied by assumed business revenue margin |
| Expected recovered GMV | Failed amount multiplied by chosen action's total recovery probability |
| Expected recoverable revenue | Expected recovered GMV multiplied by margin |
| Net recovery value | Expected recovered GMV minus intervention cost; a GMV-based value |
| Incremental net revenue | (Action recovery minus organic recovery) × margin minus intervention cost |
| Recovery ROI | Incremental net revenue divided by intervention cost; undefined when cost is zero |
| Leakage rate | Estimated lost revenue divided by total GMV; not the failure rate |
| Expected recovery rate | Mean selected recovery probability among failed transactions |
| Retry success rate | Success share among observed authorizations with retry_count > 0 |

## Recovery assumptions
The configuration contains category baselines, action uplifts, bank adjustments, retry limit, action costs, margin and organic recovery. The parametric probability model also uses method, reason, amount, hour, prior success rate, retry behavior, segment and training-window gateway rates. It is bounded to [0,0.95]. These are explicit simulator assumptions, not learned recovery probabilities, calibrated treatment effects or historical company statistics. Synthetic failure labels alone cannot identify real counterfactual recovery.

NO_ACTION retains organic recovery. The optimizer evaluates eligible actions and chooses the highest non-negative incremental net revenue; a zero-value NO_ACTION always exists. Gross action recovery includes the organic baseline. The scenario allocation selects profitable opportunities by action share and deduplicates each transaction to its highest-value selected action. It does not simulate sequential interventions on the same transaction. Costs include configured intervention cost only; processing_fee and gateway_fee are observed synthetic descriptors and are not silently subtracted twice. Assumed margin must be interpreted as net of routine fulfillment costs.

## Failure modeling
A logistic stochastic generator combines method, bank, gateway, amount, realized latency, fraud score, customer prior failures, retry count, hour, international status and recurring status. Bernoulli sampling preserves irreducible uncertainty. Realized response, authentication and network latency are available only for retrospective diagnosis and are excluded from the pre-authorization prediction model. Fraud risk is assumed to come from a pre-authorization scoring service. Feature preprocessing is fitted only on training data.

Three models: Logistic Regression, Random Forest and XGBoost. The selected model maximizes validation average precision (reported as PR-AUC, specifically average precision, not trapezoidal area). Validation F1 selects a threshold. Test accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix and Brier loss are measured once per frozen model. Reliability diagrams diagnose calibration; probability calibration is not applied automatically. Recall estimates missed failures; precision estimates intervention burden; PR-AUC assesses positive-class ranking against the failure-prevalence baseline. Moderate metrics are expected because post-outcome information is excluded.

Permutation importance measures held-out PR-AUC loss under feature shuffling. Correlated histories can share attribution. TreeSHAP explains the XGBoost model in log-odds, explicitly labeled if it is not the selected model. Selected-model local sensitivity replaces one feature with its training median/mode; the changes are not additive, causal, or SHAP explanations.

## Statistical limitations
Provider confidence intervals are Wilson intervals, descriptive only. A 100-transaction guard avoids tiny-sample rankings but does not adjust customer mix. PSI uses training quantile bins and epsilon smoothing; performance monitoring uses only test-period labels. PSI is a signal for investigation, not proof of model decay. Repeated failures flag payment friction; no churn label is available.

## Sources for implementation semantics
- https://scikit-learn.org/stable/common_pitfalls.html
- https://scikit-learn.org/stable/modules/permutation_importance.html
- https://docs.streamlit.io/develop/api-reference/app-testing
