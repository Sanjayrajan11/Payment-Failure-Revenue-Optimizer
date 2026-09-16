# Complete data dictionary

This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.

Data sources are synthetic: generator, cleaning, feature transform, ML output or economic simulation. A Yes leakage risk means the field is forbidden as a pre-authorization predictor. Conditional prior-history risks are documented below. Monetary *_paise columns are exact integer paise; INR float columns are display conveniences.

| Name | Type | Description | Example | Business meaning | Data source | ML feature? | Potential leakage risk? |
|---|---|---|---|---|---|---|---|
| transaction_id | object | Unique observed authorization identifier; not an order ID | T000000000 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| customer_id | object | Stable synthetic customer key | C0019981 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| merchant_id | int64 | Stable synthetic merchant key | 414 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| transaction_timestamp | datetime64[ns] | Observed authorization timestamp in UTC; simulated business hours use UTC for reproducibility | 2025-01-01 00:00:03 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| transaction_amount | float64 | Authorization amount in INR, display representation of exact paise | 1553.99 | Financial measurement; see metric contract | Synthetic generator | Yes | No |
| payment_method | object | Chosen authorization instrument | UPI | Model input | Synthetic generator | Yes | No |
| bank | object | Synthetic issuer/bank label; Unknown means missing | Punjab National Bank | Model input | Synthetic generator | Yes | No |
| payment_gateway | object | Synthetic gateway label; Unknown means missing | Razorpay | Model input | Synthetic generator | Yes | No |
| merchant_category | object | Merchant business category stable per merchant | Healthcare | Model input | Synthetic generator | Yes | No |
| customer_age | int64 | Synthetic customer age in years; missing values imputed to 35 | 31 | Model input | Synthetic generator | Yes | No |
| customer_city | object | Synthetic customer home city | Delhi | Audit / diagnostic / reporting | Synthetic generator | No | No |
| customer_state | object | Synthetic customer home state | Delhi | Audit / diagnostic / reporting | Synthetic generator | No | No |
| customer_segment | object | Synthetic customer profile assigned before events | Occasional Customer | Model input | Synthetic generator | Yes | No |
| device_type | object | Device used for the authorization | Mobile | Model input | Synthetic generator | Yes | No |
| operating_system | object | Client operating system | Android | Audit / diagnostic / reporting | Synthetic generator | No | No |
| browser | object | Client browser label | Chrome | Audit / diagnostic / reporting | Synthetic generator | No | No |
| network_type | object | Connection technology known at authorization | 5G | Model input | Synthetic generator | Yes | No |
| is_international | bool | International payment indicator | False | Model input | Synthetic generator | Yes | No |
| is_recurring | bool | Recurring payment indicator | False | Model input | Synthetic generator | Yes | No |
| transaction_type | object | Purchase or recurring authorization | Purchase | Audit / diagnostic / reporting | Synthetic generator | No | No |
| account_age_days | int64 | Account age at authorization | 197 | Model input | Synthetic generator | Yes | No |
| customer_transaction_count | int64 | Number of observed earlier authorizations before this row | 0 | Model input | Synthetic generator | Yes | No |
| customer_previous_successes | int64 | Successful earlier authorizations only | 0 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| customer_previous_failures | int64 | Failed earlier authorizations only | 0 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| customer_previous_failure_rate | float64 | Previous failures divided by previous count, zero for no history | 0.0 | Model input | Synthetic generator | Yes | No |
| customer_previous_success_rate | float64 | Previous successes divided by previous count, zero for no history | 0.0 | Model input | Synthetic generator | Yes | No |
| customer_lifetime_value | float64 | Cumulative prior successful GMV in INR; historical value proxy, not forecast profit | 0.0 | Financial measurement; see metric contract | Synthetic generator | Yes | No |
| gateway_response_time_ms | float64 | Realized gateway response duration; post-authorization diagnostic only | 509.0 | Audit / diagnostic / reporting | Synthetic generator | No | Yes |
| authentication_time_ms | float64 | Realized authentication duration; post-authorization diagnostic only | 1509.0 | Audit / diagnostic / reporting | Synthetic generator | No | Yes |
| network_latency_ms | float64 | Realized network latency; capped at 10000 ms during cleaning | 145.0 | Audit / diagnostic / reporting | Synthetic generator | No | Yes |
| fraud_risk_score | float64 | Assumed available pre-authorization risk score, bounded 0 to 1 | 0.10015011424360225 | Model input | Synthetic generator | Yes | No |
| retry_count | int64 | Earlier attempts from simulated external retry history, not all present in this dataset | 0 | Model input | Synthetic generator | Yes | No |
| previous_retry_success | int64 | Simulated binary prior retry-behavior indicator from external history | 1 | Model input | Synthetic generator | Yes | No |
| failure_category | object | Observed broad failure category or None | None | Audit / diagnostic / reporting | Synthetic generator | No | Yes |
| payment_failed | int64 | Observed target: 1 failed and 0 successful | 0 | Audit / diagnostic / reporting | Synthetic generator | No | Yes |
| failure_reason | object | Observed detailed failure code or NONE | NONE | Audit / diagnostic / reporting | Synthetic generator | No | Yes |
| transaction_status | object | Observed Success or Failed label | Success | Audit / diagnostic / reporting | Synthetic generator | No | Yes |
| processing_fee | float64 | Synthetic processing fee in INR; descriptive, not optimization cost | 1.55 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| gateway_fee | float64 | Synthetic gateway fee in INR; descriptive, not optimization cost | 0.0 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| estimated_customer_value | float64 | Illustrative historical GMV-based value proxy in INR; not a calibrated lifetime forecast | 124.32 | Audit / diagnostic / reporting | Synthetic generator | No | No |
| latency_outlier_flag | bool | Flag for realized latency above 10000 ms before clipping | False | Audit / diagnostic / reporting | Cleaning pipeline | No | Yes |
| transaction_date | object | UTC date key in ISO format | 2025-01-01 | Audit / diagnostic / reporting | Feature transform | No | No |
| transaction_hour | int32 | UTC hour of authorization, 0 to 23 | 0 | Model input | Feature transform | Yes | No |
| day_of_week | object | UTC weekday name | Wednesday | Audit / diagnostic / reporting | Feature transform | No | No |
| is_weekend | int64 | Saturday or Sunday indicator | 0 | Model input | Feature transform | Yes | No |
| amount_paise | int64 | Exact authorization amount as integer paise | 155399 | Financial measurement; see metric contract | Feature transform | No | No |
| transaction_value_band | object | Descriptive INR transaction amount band | 1,000–2,500 | Audit / diagnostic / reporting | Feature transform | No | No |
| failure_risk_score | float64 | Selected-model predicted failure probability times 100 | 14.560929315802404 | Audit / diagnostic / reporting | ML pipeline | No | Yes |
| risk_level | object | Continuous probability bands: [0,.2], (.2,.4], (.4,.6], (.6,.8], (.8,1] | Very Low | Audit / diagnostic / reporting | ML pipeline | No | Yes |
| evaluation_partition | object | Chronological Train, Validation or Test marker | Train | Audit / diagnostic / reporting | ML pipeline | No | Yes |
| recovery_probability | float64 | Assumed total recovery probability under the selected intervention | 0.0 | Audit / diagnostic / reporting | Economic simulation | No | Yes |
| cost_paise | int64 | Selected intervention cost in integer paise | 0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| expected_recovery_paise | int64 | Total expected recovered GMV under the selected action, integer paise | 0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| net_recovery_paise | int64 | Expected recovered GMV minus action cost; integer paise | 0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| incremental_net_revenue_paise | int64 | Margin-adjusted recovery uplift over no action minus cost; integer paise | 0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| expected_revenue_paise | int64 | Margin-adjusted total recovered GMV; integer paise | 0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| customer_action_required | object | True for notification or payment-method invitation; not automatic switching | True | Audit / diagnostic / reporting | Economic simulation | No | Yes |
| alternative_gateway | object | Historical eligible alternate gateway label, if recommended |  | Audit / diagnostic / reporting | Economic simulation | No | Yes |
| alternative_method | object | Customer-confirmed alternative instrument, if recommended | Credit Card | Audit / diagnostic / reporting | Economic simulation | No | Yes |
| retry_delay_minutes | float64 | Assumed wait before retry: 2 minutes or 1440 minutes | 0.0 | Audit / diagnostic / reporting | Economic simulation | No | Yes |
| recommended_action | object | Highest-value eligible action or NO_ACTION | NO_ACTION | Audit / diagnostic / reporting | Economic simulation | No | Yes |
| failed_gmv_paise | int64 | Amount for failed authorizations, zero otherwise | 0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| at_risk_gmv_paise | int64 | Failed amount net of assumed organic recovery; integer paise | 0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| estimated_lost_revenue_paise | int64 | At-risk GMV times margin; integer paise | 0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| expected_recoverable_revenue | float64 | Expected recovered business revenue in INR, convenience display | 0.0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| retry_cost | float64 | Chosen action cost in INR, including non-retry actions | 0.0 | Financial measurement; see metric contract | Economic simulation | No | Yes |
| net_recovery_value | float64 | Expected recovered GMV minus cost in INR, convenience display | 0.0 | Financial measurement; see metric contract | Economic simulation | No | Yes |

Prior customer histories and fraud scores are safe only when genuinely computed before authorization. This generator captures prior event histories before the current outcome. External retry behavior is simulated, not inferred from future outcomes. Recovery fields apply to failures only; successful rows use zero financial recovery amounts and may have null action-detail fields.

The action_candidates table adds `action`, `eligible`, `baseline_recovery_paise`, and `incremental_revenue_paise`: respectively candidate intervention, rules eligibility, no-action expected GMV and gross incremental margin-adjusted revenue. These are all post-failure simulation outputs and must never enter the pre-authorization predictor.
