-- PostgreSQL DDL generated from the application schema.

CREATE TABLE banks (
	bank VARCHAR NOT NULL, 
	PRIMARY KEY (bank)
)

;

CREATE TABLE customers (
	customer_id VARCHAR NOT NULL, 
	customer_city VARCHAR, 
	customer_state VARCHAR, 
	customer_segment VARCHAR, 
	customer_age INTEGER, 
	PRIMARY KEY (customer_id)
)

;

CREATE TABLE failure_reasons (
	failure_reason VARCHAR NOT NULL, 
	failure_category VARCHAR, 
	PRIMARY KEY (failure_reason)
)

;

CREATE TABLE gateways (
	payment_gateway VARCHAR NOT NULL, 
	PRIMARY KEY (payment_gateway)
)

;

CREATE TABLE merchants (
	merchant_id SERIAL NOT NULL, 
	merchant_category VARCHAR, 
	PRIMARY KEY (merchant_id)
)

;

CREATE TABLE transactions (
	transaction_id VARCHAR NOT NULL, 
	customer_id VARCHAR NOT NULL, 
	merchant_id INTEGER, 
	bank VARCHAR, 
	payment_gateway VARCHAR, 
	failure_reason VARCHAR, 
	transaction_timestamp TIMESTAMP WITHOUT TIME ZONE, 
	transaction_date VARCHAR, 
	transaction_hour INTEGER, 
	payment_method VARCHAR, 
	payment_failed INTEGER, 
	transaction_amount NUMERIC(16, 2), 
	amount_paise INTEGER, 
	gateway_response_time_ms INTEGER, 
	retry_count INTEGER, 
	PRIMARY KEY (transaction_id), 
	FOREIGN KEY(customer_id) REFERENCES customers (customer_id), 
	FOREIGN KEY(merchant_id) REFERENCES merchants (merchant_id), 
	FOREIGN KEY(bank) REFERENCES banks (bank), 
	FOREIGN KEY(payment_gateway) REFERENCES gateways (payment_gateway), 
	FOREIGN KEY(failure_reason) REFERENCES failure_reasons (failure_reason)
)

;

CREATE TABLE optimization_recommendations (
	transaction_id VARCHAR NOT NULL, 
	recommended_action VARCHAR, 
	recovery_probability NUMERIC(8, 6), 
	estimated_lost_revenue NUMERIC(16, 2), 
	expected_recovered_gmv NUMERIC(16, 2), 
	expected_recoverable_revenue NUMERIC(16, 2), 
	optimization_cost NUMERIC(16, 2), 
	net_recovery_value NUMERIC(16, 2), 
	incremental_net_revenue NUMERIC(16, 2), 
	PRIMARY KEY (transaction_id), 
	FOREIGN KEY(transaction_id) REFERENCES transactions (transaction_id)
)

;

CREATE TABLE payment_attempts (
	attempt_id VARCHAR NOT NULL, 
	transaction_id VARCHAR, 
	attempt_number INTEGER, 
	is_retry INTEGER, 
	success INTEGER, 
	PRIMARY KEY (attempt_id), 
	FOREIGN KEY(transaction_id) REFERENCES transactions (transaction_id)
)

;

CREATE TABLE transaction_features (
	transaction_id VARCHAR NOT NULL, 
	failure_risk_score NUMERIC(8, 4), 
	risk_level VARCHAR, 
	customer_previous_failure_rate NUMERIC(8, 6), 
	customer_lifetime_value NUMERIC(16, 2), 
	PRIMARY KEY (transaction_id), 
	FOREIGN KEY(transaction_id) REFERENCES transactions (transaction_id)
)

;
CREATE INDEX ix_transactions_customer_id ON transactions (customer_id);
CREATE INDEX ix_transactions_payment_failed ON transactions (payment_failed);
CREATE INDEX ix_transactions_transaction_date ON transactions (transaction_date);
CREATE INDEX ix_transactions_payment_method ON transactions (payment_method);
CREATE INDEX ix_transactions_bank ON transactions (bank);
CREATE INDEX ix_transactions_transaction_timestamp ON transactions (transaction_timestamp);
CREATE INDEX ix_transactions_payment_gateway ON transactions (payment_gateway);
CREATE INDEX ix_recommendation_action ON optimization_recommendations (recommended_action);
