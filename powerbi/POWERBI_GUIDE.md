# Power BI implementation guide
This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.

Run `python powerbi/export.py` after the pipeline. Import CSV files from `powerbi/exports` using UTF-8. This repository supplies an implementation guide and export pipeline, not a fabricated .pbix file.

## Star schema
FactTransactions has one observed authorization per transaction_id. Create many-to-one, single-direction relationships from its customer_id, bank, payment_gateway, payment_method, transaction_date and failure_reason to the identically named unique keys in DimCustomer, DimBank, DimGateway, DimPaymentMethod, DimDate and DimFailureReason. Mark DimDate as the date table. Disable automatic date tables. Do not join payment_attempts as additional fact rows.

Set monetary *_paise columns to Whole Number. Amount columns used for presentation can use Fixed Decimal Number. Use INR format `₹ #,##0.00;[Red](₹ #,##0.00)` and locale English (India); for compact cards create optional display measures divided by 100000 or 10000000 with explicit Lakh/Crore labels. Keep numeric base measures for charts.

## DAX measures
```dax
Total Transactions = COUNTROWS(FactTransactions)
Total GMV = DIVIDE(SUM(FactTransactions[amount_paise]), 100)
Successful GMV = CALCULATE([Total GMV], FactTransactions[payment_failed] = 0)
Failed GMV = CALCULATE([Total GMV], FactTransactions[payment_failed] = 1)
Success Rate = DIVIDE(CALCULATE([Total Transactions], FactTransactions[payment_failed] = 0), [Total Transactions])
Failure Rate = DIVIDE(CALCULATE([Total Transactions], FactTransactions[payment_failed] = 1), [Total Transactions])
Average Transaction Value = DIVIDE([Total GMV], [Total Transactions])
Failed GMV % = DIVIDE([Failed GMV], [Total GMV])
Revenue Leakage = DIVIDE(SUM(FactTransactions[estimated_lost_revenue_paise]), 100)
Expected Recovery = DIVIDE(SUM(FactTransactions[expected_recovery_paise]), 100)
Expected Recovered Revenue = DIVIDE(SUM(FactTransactions[expected_revenue_paise]), 100)
Recovery Rate = DIVIDE(SUM(FactTransactions[recovery_probability]), CALCULATE([Total Transactions], FactTransactions[payment_failed] = 1))
Retry Success Rate = DIVIDE(CALCULATE([Total Transactions], FactTransactions[retry_count] > 0, FactTransactions[payment_failed] = 0), CALCULATE([Total Transactions], FactTransactions[retry_count] > 0))
Optimization Cost = DIVIDE(SUM(FactTransactions[cost_paise]), 100)
Net Recovery = DIVIDE(SUM(FactTransactions[net_recovery_paise]), 100)
Incremental Net Revenue = DIVIDE(SUM(FactTransactions[incremental_net_revenue_paise]), 100)
Recovery ROI = DIVIDE([Incremental Net Revenue], [Optimization Cost])
```

## Report pages
1. Executive: GMV, success, failed GMV, leakage and incremental net revenue cards; daily trends.
2. Failure intelligence: bank/method/gateway slicers, reason matrix and hourly heatmap.
3. Revenue: category Pareto, margin-adjusted leakage and recovery queue.
4. Risk: bands, held-out model metrics, calibration and permutation importance imported from reports.
5. Recovery: action allocation, cost and expected value; display SIMULATED / ESTIMATED prominently.
6. Customers and providers: repeat failures, confidence intervals and minimum-volume notes.

Use transaction date, method, bank, gateway and segment slicers with synchronized filtering. Add tooltip definitions distinguishing GMV, revenue, total recovery and incremental value. Reconcile unfiltered cards to reports/summary.json to two decimal places; sample transaction-level paise rows to verify imports. A blank ROI is correct when costs are zero. Do not publish real-company performance claims.
