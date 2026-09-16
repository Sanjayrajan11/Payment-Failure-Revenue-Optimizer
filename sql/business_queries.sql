-- Q01: Monthly GMV
SELECT SUBSTR(transaction_date,1,7) month,SUM(transaction_amount) gmv FROM analytics_transactions GROUP BY 1 ORDER BY 1;

-- Q02: Monthly failure rate
SELECT SUBSTR(transaction_date,1,7) month,AVG(1.0*payment_failed) failure_rate FROM analytics_transactions GROUP BY 1 ORDER BY 1;

-- Q03: Failure and GMV by payment_method
SELECT payment_method,COUNT(*) transactions,AVG(1.0*payment_failed) failure_rate,SUM(CASE WHEN payment_failed=1 THEN transaction_amount ELSE 0 END) failed_gmv FROM analytics_transactions GROUP BY payment_method HAVING COUNT(*)>=100 ORDER BY failed_gmv DESC;

-- Q04: Leakage and recovery by payment_method
SELECT payment_method,SUM(estimated_lost_revenue) leakage,SUM(expected_recoverable_revenue) expected_revenue,SUM(incremental_net_revenue) incremental_net_revenue FROM analytics_transactions GROUP BY payment_method ORDER BY leakage DESC;

-- Q05: Failure and GMV by bank
SELECT bank,COUNT(*) transactions,AVG(1.0*payment_failed) failure_rate,SUM(CASE WHEN payment_failed=1 THEN transaction_amount ELSE 0 END) failed_gmv FROM analytics_transactions GROUP BY bank HAVING COUNT(*)>=100 ORDER BY failed_gmv DESC;

-- Q06: Leakage and recovery by bank
SELECT bank,SUM(estimated_lost_revenue) leakage,SUM(expected_recoverable_revenue) expected_revenue,SUM(incremental_net_revenue) incremental_net_revenue FROM analytics_transactions GROUP BY bank ORDER BY leakage DESC;

-- Q07: Failure and GMV by payment_gateway
SELECT payment_gateway,COUNT(*) transactions,AVG(1.0*payment_failed) failure_rate,SUM(CASE WHEN payment_failed=1 THEN transaction_amount ELSE 0 END) failed_gmv FROM analytics_transactions GROUP BY payment_gateway HAVING COUNT(*)>=100 ORDER BY failed_gmv DESC;

-- Q08: Leakage and recovery by payment_gateway
SELECT payment_gateway,SUM(estimated_lost_revenue) leakage,SUM(expected_recoverable_revenue) expected_revenue,SUM(incremental_net_revenue) incremental_net_revenue FROM analytics_transactions GROUP BY payment_gateway ORDER BY leakage DESC;

-- Q09: Failure and GMV by customer_state
SELECT customer_state,COUNT(*) transactions,AVG(1.0*payment_failed) failure_rate,SUM(CASE WHEN payment_failed=1 THEN transaction_amount ELSE 0 END) failed_gmv FROM analytics_transactions GROUP BY customer_state HAVING COUNT(*)>=100 ORDER BY failed_gmv DESC;

-- Q10: Leakage and recovery by customer_state
SELECT customer_state,SUM(estimated_lost_revenue) leakage,SUM(expected_recoverable_revenue) expected_revenue,SUM(incremental_net_revenue) incremental_net_revenue FROM analytics_transactions GROUP BY customer_state ORDER BY leakage DESC;

-- Q11: Failure and GMV by customer_segment
SELECT customer_segment,COUNT(*) transactions,AVG(1.0*payment_failed) failure_rate,SUM(CASE WHEN payment_failed=1 THEN transaction_amount ELSE 0 END) failed_gmv FROM analytics_transactions GROUP BY customer_segment HAVING COUNT(*)>=100 ORDER BY failed_gmv DESC;

-- Q12: Leakage and recovery by customer_segment
SELECT customer_segment,SUM(estimated_lost_revenue) leakage,SUM(expected_recoverable_revenue) expected_revenue,SUM(incremental_net_revenue) incremental_net_revenue FROM analytics_transactions GROUP BY customer_segment ORDER BY leakage DESC;

-- Q13: Failure and GMV by failure_category
SELECT failure_category,COUNT(*) transactions,AVG(1.0*payment_failed) failure_rate,SUM(CASE WHEN payment_failed=1 THEN transaction_amount ELSE 0 END) failed_gmv FROM analytics_transactions GROUP BY failure_category HAVING COUNT(*)>=100 ORDER BY failed_gmv DESC;

-- Q14: Leakage and recovery by failure_category
SELECT failure_category,SUM(estimated_lost_revenue) leakage,SUM(expected_recoverable_revenue) expected_revenue,SUM(incremental_net_revenue) incremental_net_revenue FROM analytics_transactions GROUP BY failure_category ORDER BY leakage DESC;

-- Q15: High value failures
SELECT transaction_id,transaction_amount,bank,failure_reason FROM analytics_transactions WHERE payment_failed=1 AND transaction_amount>=25000 ORDER BY transaction_amount DESC LIMIT 100;

-- Q16: Repeated failure customers
SELECT customer_id,COUNT(*) failures,SUM(transaction_amount) failed_gmv FROM analytics_transactions WHERE payment_failed=1 GROUP BY customer_id HAVING COUNT(*)>=3 ORDER BY failures DESC LIMIT 100;

-- Q17: Daily failure trends
SELECT transaction_date,COUNT(*) volume,AVG(1.0*payment_failed) failure_rate FROM analytics_transactions GROUP BY 1 ORDER BY 1;

-- Q18: Observed retry success
SELECT attempt_number,COUNT(*) attempts,AVG(1.0*success) success_rate FROM payment_attempts WHERE is_retry=1 GROUP BY attempt_number;

-- Q19: Gateway ranking
WITH g AS (SELECT payment_gateway,COUNT(*) n,AVG(1.0*payment_failed) rate FROM transactions GROUP BY 1 HAVING COUNT(*)>=100) SELECT *,RANK() OVER(ORDER BY rate) performance_rank FROM g;

-- Q20: Method ranking
WITH g AS (SELECT payment_method,AVG(1.0*payment_failed) rate FROM transactions GROUP BY 1 HAVING COUNT(*)>=100) SELECT *,DENSE_RANK() OVER(ORDER BY rate) performance_rank FROM g;
