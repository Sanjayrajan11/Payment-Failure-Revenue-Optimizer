"""Deterministic synthetic Indian payment ecosystem; no real company data."""

import numpy as np
import pandas as pd

BANKS = [
    "HDFC Bank",
    "ICICI Bank",
    "State Bank of India",
    "Axis Bank",
    "Kotak Mahindra Bank",
    "IndusInd Bank",
    "Federal Bank",
    "Yes Bank",
    "IDFC FIRST Bank",
    "Bank of Baroda",
    "Punjab National Bank",
    "Canara Bank",
    "Union Bank of India",
    "AU Small Finance Bank",
]
GATEWAYS = ["Razorpay", "Cashfree", "PayU", "CCAvenue", "Stripe India"]
METHODS = ["UPI", "Credit Card", "Debit Card", "Net Banking", "Wallet", "EMI", "BNPL"]
SEGMENTS = [
    "New Customer",
    "Occasional Customer",
    "Regular Customer",
    "High Value Customer",
    "VIP Customer",
]
REASONS = {
    "Technical Failure": "GATEWAY_TIMEOUT",
    "Gateway Failure": "GATEWAY_UNAVAILABLE",
    "Bank Decline": "BANK_DECLINED",
    "Insufficient Funds": "INSUFFICIENT_BALANCE",
    "Authentication Failure": "OTP_FAILED",
    "Fraud/Risk Decline": "FRAUD_RISK_BLOCK",
    "Network Failure": "NETWORK_TIMEOUT",
    "Expired Card": "CARD_EXPIRED",
    "Invalid Payment Details": "INVALID_PAYMENT_DETAILS",
    "Transaction Limit Exceeded": "LIMIT_EXCEEDED",
    "Recurring Payment Failure": "RECURRING_MANDATE_FAILED",
    "Other": "UNKNOWN_ERROR",
}


def generate(c: dict) -> pd.DataFrame:
    rng = np.random.default_rng(c["random_seed"])
    n = c["dataset_size"]
    nc = max(100, n // 6)
    seg = rng.choice(5, nc, p=[0.24, 0.29, 0.30, 0.13, 0.04])
    weights = np.array([0.6, 0.8, 1.4, 1.6, 2.2])[seg]
    weights /= weights.sum()
    cid = rng.choice(nc, n, p=weights)
    times = pd.to_datetime(
        rng.integers(
            pd.Timestamp(c["start_date"]).value // 10**9,
            (pd.Timestamp(c["end_date"]) + pd.Timedelta(days=1)).value // 10**9,
            n,
        ),
        unit="s",
    )
    order = np.argsort(times)
    times = times[order]
    cid = cid[order]
    cities = np.array(
        [
            "Chennai",
            "Mumbai",
            "Bengaluru",
            "Hyderabad",
            "Delhi",
            "Kolkata",
            "Pune",
            "Jaipur",
            "Kochi",
            "Lucknow",
        ]
    )
    states = np.array(
        [
            "Tamil Nadu",
            "Maharashtra",
            "Karnataka",
            "Telangana",
            "Delhi",
            "West Bengal",
            "Maharashtra",
            "Rajasthan",
            "Kerala",
            "Uttar Pradesh",
        ]
    )
    loc = rng.integers(0, 10, nc)
    ages = rng.integers(18, 76, nc)
    origin_age = rng.integers(0, 1800, nc)
    amounts = (
        np.exp(rng.normal(7.0, 1.05, n)) * np.array([0.8, 1, 1.05, 1.7, 2.8])[seg[cid]]
    )
    tail = rng.random(n) < 0.025
    amounts[tail] *= rng.uniform(8, 20, tail.sum())
    amounts = np.round(np.clip(amounts, 50, 450000), 2)
    method = rng.choice(METHODS, n, p=[0.49, 0.20, 0.13, 0.07, 0.05, 0.035, 0.025])
    bank = rng.choice(
        BANKS,
        n,
        p=[
            0.15,
            0.13,
            0.18,
            0.11,
            0.07,
            0.045,
            0.035,
            0.04,
            0.045,
            0.055,
            0.04,
            0.045,
            0.035,
            0.02,
        ],
    )
    gateway = rng.choice(GATEWAYS, n, p=[0.36, 0.25, 0.21, 0.13, 0.05])
    network = rng.choice(["WiFi", "5G", "4G", "3G"], n, p=[0.30, 0.27, 0.38, 0.05])
    latency = rng.lognormal(4.2, 0.55, n) + (network == "3G") * 150
    response = rng.lognormal(5.5, 0.65, n) + (gateway == "CCAvenue") * 70
    auth = rng.lognormal(7.3, 0.7, n)
    fraud = rng.beta(1.4, 7, n)
    recurring = rng.random(n) < 0.12
    international = rng.random(n) < 0.025
    device = rng.choice(["Mobile", "Desktop", "Tablet"], n, p=[0.79, 0.18, 0.03])
    retry = rng.choice([0, 1, 2, 3], n, p=[0.87, 0.085, 0.035, 0.01])
    # Histories are updated strictly AFTER each authorization, never from future rows.
    count = np.zeros(nc, dtype=int)
    successes = count.copy()
    failures = count.copy()
    lifetime = np.zeros(nc, dtype=np.int64)
    hist = np.zeros((n, 4), dtype=np.int64)
    outcome = np.zeros(n, dtype=int)
    base = -2.45 + np.array(
        [dict(zip(METHODS, [0, 0.22, 0.30, 0.4, 0.08, 0.45, 0.5]))[m] for m in method]
    )
    base += np.array(
        [dict(zip(GATEWAYS, [0, 0.08, 0.12, 0.25, 0.18]))[g] for g in gateway]
    )
    base += np.array([BANKS.index(b) * 0.018 for b in bank])
    base += (
        0.23 * np.log1p(amounts / 3000)
        + 0.8 * (latency > 180)
        + 0.45 * (response > 700)
    )
    base += (
        0.55 * ((auth > 3500) & np.isin(method, ["Credit Card", "Debit Card"]))
        + 1.1 * fraud
    )
    base += (
        0.25 * (times.hour < 6) + 0.45 * international + 0.14 * recurring + 0.18 * retry
    )
    u = rng.random(n)
    for i, customer in enumerate(cid):
        hist[i] = [
            count[customer],
            successes[customer],
            failures[customer],
            lifetime[customer],
        ]
        prior = failures[customer] / max(count[customer], 1)
        p = 1 / (1 + np.exp(-(base[i] + 0.65 * prior)))
        outcome[i] = u[i] < p
        count[customer] += 1
        failures[customer] += outcome[i]
        successes[customer] += 1 - outcome[i]
        lifetime[customer] += int(round(amounts[i] * 100)) * (1 - outcome[i])
    categories = np.array(list(REASONS))
    cat = []
    for i in range(n):
        if not outcome[i]:
            cat.append("None")
            continue
        w = np.array([1.0, 1.0, 1.4, 1.6, 1.0, 0.25, 0.7, 0.25, 0.35, 0.4, 0.2, 0.3])
        w[0:2] *= 1 + response[i] / 600
        w[6] *= 1 + latency[i] / 120
        w[5] *= 1 + fraud[i] * 8
        w[4] *= 1 + auth[i] / 2500
        if method[i] not in ["Credit Card", "Debit Card", "EMI"]:
            w[7] = 0
        if not recurring[i]:
            w[10] = 0
        cat.append(rng.choice(categories, p=w / w.sum()))
    d = pd.DataFrame(
        dict(
            transaction_id=[f"T{i:09d}" for i in range(n)],
            customer_id=[f"C{x:07d}" for x in cid],
            merchant_id=rng.integers(1, 801, n),
            transaction_timestamp=times,
            transaction_amount=amounts,
            payment_method=method,
            bank=bank,
            payment_gateway=gateway,
            merchant_category=np.array(
                [
                    "Retail",
                    "Travel",
                    "Food",
                    "Electronics",
                    "Education",
                    "Subscriptions",
                    "Healthcare",
                    "Services",
                ]
            )[rng.integers(1, 801, n) % 8],
            customer_age=ages[cid],
            customer_city=cities[loc[cid]],
            customer_state=states[loc[cid]],
            customer_segment=np.array(SEGMENTS)[seg[cid]],
            device_type=device,
            operating_system=np.where(
                device == "Desktop",
                "Windows",
                rng.choice(["Android", "iOS"], n, p=[0.78, 0.22]),
            ),
            browser=rng.choice(
                ["Chrome", "Safari", "Firefox", "Edge"], n, p=[0.69, 0.21, 0.05, 0.05]
            ),
            network_type=network,
            is_international=international,
            is_recurring=recurring,
            transaction_type=np.where(recurring, "Recurring", "Purchase"),
            account_age_days=origin_age[cid]
            + (times - pd.Timestamp(c["start_date"])).days,
            customer_transaction_count=hist[:, 0],
            customer_previous_successes=hist[:, 1],
            customer_previous_failures=hist[:, 2],
            customer_previous_failure_rate=hist[:, 2] / np.maximum(hist[:, 0], 1),
            customer_previous_success_rate=hist[:, 1] / np.maximum(hist[:, 0], 1),
            customer_lifetime_value=hist[:, 3] / 100,
            gateway_response_time_ms=np.round(response),
            authentication_time_ms=np.round(auth),
            network_latency_ms=np.round(latency),
            fraud_risk_score=fraud,
            retry_count=retry,
            previous_retry_success=(rng.random(n) < 0.4).astype(int),
            failure_category=cat,
            payment_failed=outcome,
        )
    )
    # merchant category is dimensionally consistent
    d["merchant_category"] = np.array(
        [
            "Retail",
            "Travel",
            "Food",
            "Electronics",
            "Education",
            "Subscriptions",
            "Healthcare",
            "Services",
        ]
    )[d.merchant_id % 8]
    d["failure_reason"] = d.failure_category.map(REASONS).fillna("NONE")
    d.loc[
        (d.payment_method == "UPI") & (d.failure_category == "Technical Failure"),
        "failure_reason",
    ] = "UPI_TIMEOUT"
    d["transaction_status"] = np.where(outcome, "Failed", "Success")
    d["processing_fee"] = np.round(amounts * 0.001, 2)
    d["gateway_fee"] = np.round(amounts * np.where(method == "UPI", 0, 0.015), 2)
    d["estimated_customer_value"] = np.round(
        d.customer_lifetime_value * 0.08 + amounts * 0.08, 2
    )
    return d


def corrupt(d: pd.DataFrame, c: dict) -> pd.DataFrame:
    rng = np.random.default_rng(c["random_seed"] + 1)
    r = d.copy()
    n = len(r)
    # 1% missingness across non-key cells; retain IDs, outcomes, reasons and money for audit integrity.
    cols = [
        "bank",
        "payment_gateway",
        "device_type",
        "network_type",
        "customer_age",
        "browser",
        "operating_system",
    ]
    for col in cols:
        r.loc[rng.choice(n, max(1, n // 16), replace=False), col] = np.nan
    r.loc[rng.choice(n, max(1, n // 2000), replace=False), "payment_method"] = "INVALID"
    r.loc[rng.choice(n, max(1, n // 2500), replace=False), "transaction_amount"] = -1
    r.loc[rng.choice(n, max(1, n // 2500), replace=False), "transaction_timestamp"] = (
        pd.Timestamp("2099-01-01")
    )
    r.loc[rng.choice(n, max(1, n // 2500), replace=False), "network_latency_ms"] = (
        999999
    )
    return pd.concat(
        [r, r.sample(frac=0.002, random_state=c["random_seed"])], ignore_index=True
    )
