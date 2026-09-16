-- Q21: Top loss causes
SELECT failure_reason,SUM(estimated_lost_revenue) leakage FROM analytics_transactions GROUP BY 1 ORDER BY 2 DESC LIMIT 10;

-- Q22: Recovery priority
SELECT transaction_id,recommended_action,incremental_net_revenue,ROW_NUMBER() OVER(ORDER BY incremental_net_revenue DESC,transaction_id) priority FROM optimization_recommendations WHERE incremental_net_revenue>0 LIMIT 100;

-- Q23: Customer leakage
SELECT customer_id,SUM(estimated_lost_revenue) leakage,SUM(expected_recoverable_revenue) recovery FROM analytics_transactions GROUP BY 1 ORDER BY 2 DESC LIMIT 100;

-- Q24: Daily spikes versus trailing days
WITH d AS (SELECT transaction_date,AVG(1.0*payment_failed) rate FROM transactions GROUP BY 1),r AS (SELECT *,AVG(rate) OVER(ORDER BY transaction_date ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) trailing_rate FROM d) SELECT * FROM r WHERE rate>trailing_rate*1.15;

-- Q25: Hourly patterns
SELECT transaction_hour,COUNT(*) n,AVG(1.0*payment_failed) rate FROM transactions GROUP BY 1 ORDER BY 1;

-- Q26: Month over month changes
WITH m AS (SELECT SUBSTR(transaction_date,1,7) month,AVG(1.0*payment_failed) rate FROM transactions GROUP BY 1) SELECT *,rate-LAG(rate) OVER(ORDER BY month) change FROM m;

-- Q27: Customer next observed transaction
SELECT customer_id,transaction_id,transaction_timestamp,LEAD(transaction_timestamp) OVER(PARTITION BY customer_id ORDER BY transaction_timestamp,transaction_id) next_transaction FROM transactions LIMIT 100;

-- Q28: Latest customer attempt
WITH r AS (SELECT *,ROW_NUMBER() OVER(PARTITION BY customer_id ORDER BY transaction_timestamp DESC,transaction_id DESC) rn FROM transactions) SELECT customer_id,transaction_id,payment_failed FROM r WHERE rn=1 LIMIT 100;

-- Q29: Rolling daily GMV
WITH d AS (SELECT transaction_date,SUM(transaction_amount) gmv FROM transactions GROUP BY 1) SELECT *,SUM(gmv) OVER(ORDER BY transaction_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) rolling_7_day_gmv FROM d;

-- Q30: Pareto leakage
WITH f AS (SELECT failure_category,SUM(estimated_lost_revenue) leakage FROM analytics_transactions GROUP BY 1) SELECT *,SUM(leakage) OVER(ORDER BY leakage DESC ROWS UNBOUNDED PRECEDING)/NULLIF(SUM(leakage) OVER(),0) cumulative_share FROM f;

-- Q31: Retry ceiling violations in recommendations
SELECT transaction_id,recommended_action,retry_count FROM analytics_transactions WHERE retry_count>=3 AND recommended_action IN ('RETRY_NOW','RETRY_LATER','CHANGE_GATEWAY');

-- Q32: Action cost and profit
SELECT recommended_action,COUNT(*) n,SUM(optimization_cost) cost,SUM(incremental_net_revenue) net_revenue FROM optimization_recommendations GROUP BY 1;

-- Q33: Gateway technical failure share
SELECT payment_gateway,AVG(CASE WHEN failure_category IN ('Technical Failure','Gateway Failure','Network Failure') THEN 1.0 ELSE 0 END) technical_rate FROM analytics_transactions GROUP BY 1;

-- Q34: Bank method interaction
SELECT bank,payment_method,COUNT(*) n,AVG(1.0*payment_failed) rate FROM transactions GROUP BY 1,2 HAVING COUNT(*)>=200 ORDER BY rate DESC;

-- Q35: Gateway method interaction
SELECT payment_gateway,payment_method,COUNT(*) n,AVG(1.0*payment_failed) rate FROM transactions GROUP BY 1,2 HAVING COUNT(*)>=200 ORDER BY rate DESC;
