
import streamlit as st
import pandas as pd
from datetime import datetime, time


def render_search_charts(filtered_df):

    st.markdown("## Transaction Analytics")

    if filtered_df.empty:
        st.info("Charts will appear when matching transactions are found.")
        return

    chart_df = filtered_df.copy()

    chart_df["timestamp"] = pd.to_datetime(
        chart_df["timestamp"],
        errors="coerce"
    )

    chart_df["amount"] = pd.to_numeric(
        chart_df["amount"],
        errors="coerce"
    )

    # Display charts in two columns
    chart_col1, chart_col2 = st.columns(2)

    # Chart 1: Transactions by city
    with chart_col1:

        st.markdown("### Transactions by City")

        if "city" in chart_df.columns:

            city_counts = (
                chart_df["city"]
                .fillna("Unknown")
                .value_counts()
                .rename_axis("City")
                .to_frame("Transactions")
            )

            st.bar_chart(city_counts)

        else:
            st.info("City information is unavailable.")

    # Chart 2: Transactions by time and city
    with chart_col2:

        st.markdown("### Transactions by Time and City")

        if {"timestamp", "city"}.issubset(chart_df.columns):

            time_city_df = chart_df.dropna(
                subset=["timestamp"]
            ).copy()

            if not time_city_df.empty:

                time_city_df["Hour"] = (
                    time_city_df["timestamp"].dt.hour
                )

                time_city_df["City"] = (
                    time_city_df["city"]
                    .fillna("Unknown")
                )

                time_city_chart = pd.pivot_table(
                    time_city_df,
                    index="Hour",
                    columns="City",
                    values="txn_id",
                    aggfunc="count",
                    fill_value=0
                )

                time_city_chart.index = [
                    f"{hour:02d}:00"
                    for hour in time_city_chart.index
                ]

                st.bar_chart(time_city_chart)

            else:
                st.info("No valid time values are available.")

        else:
            st.info("Time or city information is unavailable.")

    chart_col3, chart_col4 = st.columns(2)

    # Chart 3: Transactions by date
    with chart_col3:

        st.markdown("### Transactions by Date")

        date_df = chart_df.dropna(
            subset=["timestamp"]
        ).copy()

        if not date_df.empty:

            date_df["Date"] = (
                date_df["timestamp"].dt.strftime("%Y-%m-%d")
            )

            date_counts = (
                date_df.groupby("Date")
                .size()
                .to_frame("Transactions")
            )

            st.line_chart(date_counts)

        else:
            st.info("No valid dates are available.")

    # Chart 4: Transaction amount distribution
    with chart_col4:

        st.markdown("### Transaction Amount Distribution")

        amount_df = chart_df.dropna(
            subset=["amount"]
        ).copy()

        if not amount_df.empty:

            if amount_df["amount"].nunique() > 1:

                amount_df["Amount Range"] = pd.cut(
                    amount_df["amount"],
                    bins=5,
                    include_lowest=True
                ).astype(str)

            else:

                amount_df["Amount Range"] = (
                    amount_df["amount"].apply(
                        lambda value: f"₹{value:,.2f}"
                    )
                )

            amount_counts = (
                amount_df["Amount Range"]
                .value_counts()
                .sort_index()
                .to_frame("Transactions")
            )

            st.bar_chart(amount_counts)

        else:
            st.info("No valid transaction amounts are available.")

    # Chart 5: Risk distribution, when analysis results are available
    if "risk_level" in chart_df.columns:

        st.markdown("### Risk Level Distribution")

        risk_counts = (
            chart_df["risk_level"]
            .fillna("Unknown")
            .value_counts()
            .reindex(
                ["High", "Medium", "Low", "Not flagged", "Unknown"],
                fill_value=0
            )
        )

        risk_counts = risk_counts[
            risk_counts > 0
        ].to_frame("Transactions")

        if not risk_counts.empty:
            st.bar_chart(risk_counts)


def render_transaction_search(df):

    st.title("Transaction Search")

    st.write(
        "Search all transactions using transaction ID, "
        "date, time, amount, or location."
    )

    if df.empty:
        st.warning("No transactions available for searching.")
        return

    # Work on a copy so original transaction data is unchanged
    search_df = df.copy()

    # Check required columns
    required_columns = [
        "txn_id",
        "timestamp",
        "amount",
        "city",
        "home_city"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in search_df.columns
    ]

    if missing_columns:
        st.error(
            f"Missing required columns: {missing_columns}"
        )
        return

    # Convert search columns
    search_df["timestamp"] = pd.to_datetime(
        search_df["timestamp"],
        errors="coerce"
    )

    search_df["amount"] = pd.to_numeric(
        search_df["amount"],
        errors="coerce"
    )

    st.subheader("Search Filters")

    # Transaction ID
    txn_id = st.text_input(
        "Transaction ID",
        placeholder="Enter transaction ID"
    )

    # Date filters
    st.markdown("### Date Filters")

    enable_exact_date = st.checkbox(
        "Search by exact date"
    )

    exact_date = st.date_input(
        "Select transaction date",
        value=datetime.today().date(),
        disabled=not enable_exact_date
    )

    enable_date_range = st.checkbox(
        "Search by date range"
    )

    date_col1, date_col2 = st.columns(2)

    with date_col1:
        start_date = st.date_input(
            "Start date",
            value=datetime.today().date(),
            disabled=not enable_date_range
        )

    with date_col2:
        end_date = st.date_input(
            "End date",
            value=datetime.today().date(),
            disabled=not enable_date_range
        )

    # Time filters
    st.markdown("### Time Filters")

    enable_exact_time = st.checkbox(
        "Search by exact time"
    )

    exact_time = st.time_input(
        "Select transaction time",
        value=time(0, 0),
        disabled=not enable_exact_time
    )

    enable_time_range = st.checkbox(
        "Search by time range"
    )

    time_col1, time_col2 = st.columns(2)

    with time_col1:
        start_time = st.time_input(
            "Start time",
            value=time(0, 0),
            disabled=not enable_time_range
        )

    with time_col2:
        end_time = st.time_input(
            "End time",
            value=time(23, 59),
            disabled=not enable_time_range
        )

    # Amount filters
    st.markdown("### Amount Filters")

    enable_exact_amount = st.checkbox(
        "Search by exact amount"
    )

    exact_amount = st.number_input(
        "Enter exact amount (₹)",
        min_value=0.0,
        value=0.0,
        step=100.0,
        disabled=not enable_exact_amount
    )

    enable_amount_range = st.checkbox(
        "Search by amount range"
    )

    amount_col1, amount_col2 = st.columns(2)

    with amount_col1:
        min_amount = st.number_input(
            "Minimum amount (₹)",
            min_value=0.0,
            value=0.0,
            step=100.0,
            disabled=not enable_amount_range
        )

    with amount_col2:
        max_amount = st.number_input(
            "Maximum amount (₹)",
            min_value=0.0,
            value=100000.0,
            step=100.0,
            disabled=not enable_amount_range
        )

    # Location filter
    st.markdown("### Location Filter")

    location = st.text_input(
        "Search by transaction city or home city",
        placeholder="Example: Chennai"
    )

    # Search control
    search_button = st.button(
        "Search Transactions",
        type="primary",
        use_container_width=True
    )

    if search_button:

        filtered_df = search_df.copy()

        # Transaction ID filter
        if txn_id.strip():

            filtered_df = filtered_df[
                filtered_df["txn_id"]
                .astype("string")
                .str.contains(
                    txn_id.strip(),
                    case=False,
                    na=False,
                    regex=False
                )
            ]

        # Exact date filter
        if enable_exact_date:

            filtered_df = filtered_df[
                filtered_df["timestamp"].dt.date == exact_date
            ]

        # Date range filter
        if enable_date_range:

            if start_date > end_date:
                st.error(
                    "Start date cannot be after end date."
                )
                return

            filtered_df = filtered_df[
                (filtered_df["timestamp"].dt.date >= start_date) &
                (filtered_df["timestamp"].dt.date <= end_date)
            ]

        # Exact time filter (hour and minute)
        if enable_exact_time:

            filtered_df = filtered_df[
                (filtered_df["timestamp"].dt.hour == exact_time.hour) &
                (filtered_df["timestamp"].dt.minute == exact_time.minute)
            ]

        # Time range filter
        if enable_time_range:

            transaction_minutes = (
                filtered_df["timestamp"].dt.hour * 60
                + filtered_df["timestamp"].dt.minute
            )

            start_minutes = (
                start_time.hour * 60 + start_time.minute
            )

            end_minutes = (
                end_time.hour * 60 + end_time.minute
            )

            if start_minutes <= end_minutes:

                time_mask = (
                    (transaction_minutes >= start_minutes) &
                    (transaction_minutes <= end_minutes)
                )

            else:
                # Supports overnight ranges, such as 22:00 to 06:00
                time_mask = (
                    (transaction_minutes >= start_minutes) |
                    (transaction_minutes <= end_minutes)
                )

            filtered_df = filtered_df[time_mask]

        # Exact amount filter
        if enable_exact_amount:

            filtered_df = filtered_df[
                filtered_df["amount"] == exact_amount
            ]

        # Amount range filter
        if enable_amount_range:

            if min_amount > max_amount:
                st.error(
                    "Minimum amount cannot exceed maximum amount."
                )
                return

            filtered_df = filtered_df[
                (filtered_df["amount"] >= min_amount) &
                (filtered_df["amount"] <= max_amount)
            ]

        # Location filter
        if location.strip():

            location_mask = (
                filtered_df["city"].astype("string").str.contains(
                    location.strip(),
                    case=False,
                    na=False,
                    regex=False
                )
                |
                filtered_df["home_city"].astype("string").str.contains(
                    location.strip(),
                    case=False,
                    na=False,
                    regex=False
                )
            )

            filtered_df = filtered_df[location_mask]

        # Save results so they remain available during reruns
        st.session_state["transaction_search_results"] = (
            filtered_df.copy()
        )

    # Display the most recent submitted search results
    filtered_df = st.session_state.get(
        "transaction_search_results"
    )

    if filtered_df is not None:

        st.markdown("## Search Results")

        st.metric(
            "Matching Transactions",
            len(filtered_df)
        )

        if filtered_df.empty:

            st.warning(
                "No transactions found. Try changing your filters."
            )

        else:

            # Show charts for the exact same filtered records as the table
            render_search_charts(filtered_df)

            st.markdown("## Matching Transaction Details")

            display_columns = [
                col for col in [
                    "txn_id",
                    "customer_id",
                    "timestamp",
                    "amount",
                    "merchant_category",
                    "city",
                    "home_city",
                    "triggered_rules",
                    "rule_count",
                    "risk_level",
                    "ai_explanation",
                    "reviewer_note"
                ]
                if col in filtered_df.columns
            ]

            st.dataframe(
                filtered_df[display_columns],
                use_container_width=True,
                hide_index=True
            )

            # Download search results
            csv_data = filtered_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "Download Search Results",
                data=csv_data,
                file_name="transaction_search_results.csv",
                mime="text/csv"
            )
