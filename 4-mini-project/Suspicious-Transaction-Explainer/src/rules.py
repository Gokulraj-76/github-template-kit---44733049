
import pandas as pd


def detect_suspicious_transactions(df):

    df = df.copy()

    # Check required columns
    required_columns = [
        "txn_id",
        "customer_id",
        "timestamp",
        "amount",
        "city",
        "home_city"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if df.empty:
        raise ValueError("No valid transactions available.")

    # Convert amount and timestamp
    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="coerce"
    )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    if df["amount"].isna().any():
        raise ValueError("Invalid transaction amounts found.")

    if df["timestamp"].isna().any():
        raise ValueError("Invalid timestamps found.")

    # Rule 1: High-value transaction
    customer_average = (
        df.groupby("customer_id")["amount"]
        .transform("mean")
    )

    df["customer_avg_amount"] = customer_average

    df["high_amount_flag"] = (
        df["amount"] > 5 * df["customer_avg_amount"]
    )

    # Rule 2: Different city transaction
    transaction_city = (
        df["city"].astype("string").str.strip().str.casefold()
    )

    customer_home_city = (
        df["home_city"].astype("string").str.strip().str.casefold()
    )

    df["different_city_flag"] = (
        transaction_city != customer_home_city
    )

    # Rule 3: Night-time transaction (10 PM to 6 AM)
    transaction_hour = df["timestamp"].dt.hour

    df["night_time_flag"] = (
        (transaction_hour >= 22) |
        (transaction_hour < 6)
    )

    # Count triggered rules
    rule_columns = [
        "high_amount_flag",
        "different_city_flag",
        "night_time_flag"
    ]

    df["rule_count"] = (
        df[rule_columns].sum(axis=1)
    )

    # Store triggered rule names
    rule_names = {
        "high_amount_flag": "High-value transaction",
        "different_city_flag": "Different city transaction",
        "night_time_flag": "Night-time transaction"
    }

    df["triggered_rules"] = [
        [
            rule_names[col]
            for col in rule_columns
            if row[col]
        ]
        for _, row in df.iterrows()
    ]

    # Determine whether transaction is flagged
    df["is_flagged"] = df["rule_count"] > 0

    # Assign risk level using Python
    risk_mapping = {
        0: "Not flagged",
        1: "Low",
        2: "Medium",
        3: "High"
    }

    df["risk_level"] = df["rule_count"].map(
        risk_mapping
    )

    return df
