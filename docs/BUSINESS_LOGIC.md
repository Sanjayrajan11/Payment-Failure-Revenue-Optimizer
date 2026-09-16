# Business logic
This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.

| Situation | Eligible intervention | Guardrail |
|---|---|---|
| Technical/network timeout | Short-delay retry; later retry; alternate gateway | Confirm failure first; retry_count below cap |
| Gateway unavailable | Alternate gateway or later retry | Different gateway, minimum historical volume |
| Insufficient funds | Later retry or customer notification | No immediate retry; respect retry cap |
| Authentication, expired card, invalid details, failed mandate | Customer-confirmed method update or notification | No automated retry or routing without customer action |
| Fraud decline or fraud score ≥ 0.8 | Manual review or no action | No automated payment retry |
| Retry cap reached | Notification, customer-confirmed method update, review or no action | Never generate unlimited automatic retries |
| Unresolved high-risk authorization | Display risk and request customer confirmation if needed | Do not retry a possibly successful payment |

A method recommendation is an invitation for customer action, never an automatic substitution. Short-delay retries wait two minutes; later retries wait 24 hours. These windows are assumptions, not empirically optimized scheduling models. Later work needs idempotency keys, settlement reconciliation, mandate rules and live provider availability before any operational use.

Exposure is retrospective for the whole dataset. Recommendations choose incremental economic value, not transaction amount alone. Gateway estimates are descriptive historical comparisons; switching has assumed uplift and is not justified as a causal benefit from rankings alone. No scenario is labeled best. Increasing coverage raises expected recovery and cost and exposes more uncertain cases; compare ROI and total net value.

## Prospective prevention
The risk-scoring form also evaluates all seven action names before sending an authorization. Retries are ineligible until a confirmed failure; gateway changes, customer-confirmed method changes, notification and risk review use configurable assumed relative failure reductions. Expected preserved GMV is amount × predicted failure probability × assumed reduction. Margin-adjusted value minus cost selects the action. This is a hypothetical prevention simulation, separate from post-failure recovery and not a claim of measured causal benefit.
