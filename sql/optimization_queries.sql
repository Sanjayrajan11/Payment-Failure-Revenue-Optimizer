-- Q36: Customer frequency distribution
WITH c AS (SELECT customer_id,COUNT(*) n FROM transactions GROUP BY 1) SELECT n,COUNT(*) customers FROM c GROUP BY n ORDER BY n;

-- Q37: High risk outcomes
SELECT f.risk_level,COUNT(*) n,AVG(1.0*t.payment_failed) observed_failure_rate FROM transaction_features f JOIN transactions t ON t.transaction_id=f.transaction_id GROUP BY 1;

-- Q38: Bank top failure reason
WITH r AS (SELECT bank,failure_reason,COUNT(*) n FROM analytics_transactions WHERE payment_failed=1 GROUP BY 1,2),ranked AS (SELECT *,ROW_NUMBER() OVER(PARTITION BY bank ORDER BY n DESC,failure_reason) rn FROM r) SELECT * FROM ranked WHERE rn=1;

-- Q39: State recovery density
SELECT customer_state,SUM(incremental_net_revenue)/NULLIF(SUM(estimated_lost_revenue),0) recovery_density FROM analytics_transactions GROUP BY 1;

-- Q40: Unprofitable interventions avoided
SELECT COUNT(*) failures_without_action FROM analytics_transactions WHERE payment_failed=1 AND recommended_action='NO_ACTION';

-- Q41: Merchant category performance
SELECT m.merchant_category,COUNT(*) n,AVG(1.0*t.payment_failed) rate FROM transactions t JOIN merchants m ON t.merchant_id=m.merchant_id GROUP BY 1;

-- Q42: Missing dimension integrity
SELECT COUNT(*) orphans FROM transactions t LEFT JOIN customers c ON t.customer_id=c.customer_id WHERE c.customer_id IS NULL;

-- Q43: Value band distribution
SELECT CASE WHEN transaction_amount<1000 THEN 'Under 1000' WHEN transaction_amount<10000 THEN '1000 to 10000' ELSE '10000 plus' END value_band,COUNT(*) n,SUM(transaction_amount) gmv FROM transactions GROUP BY 1;

-- Q44: Daily incremental profit
SELECT transaction_date,SUM(incremental_net_revenue) profit FROM analytics_transactions GROUP BY 1 ORDER BY 1;

-- Q45: Gateway latency
SELECT payment_gateway,AVG(gateway_response_time_ms) average_ms FROM transactions GROUP BY 1;

-- Q46: Recovery ROI by action
SELECT recommended_action,SUM(incremental_net_revenue)/NULLIF(SUM(optimization_cost),0) roi FROM optimization_recommendations GROUP BY 1;
