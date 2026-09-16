-- PostgreSQL only: tail transaction values by method
SELECT payment_method,percentile_cont(0.50) WITHIN GROUP (ORDER BY transaction_amount) median_inr,percentile_cont(0.95) WITHIN GROUP (ORDER BY transaction_amount) p95_inr FROM transactions GROUP BY payment_method;
