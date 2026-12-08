
import streamlit as st
import pandas as pd


def render_dashboard(
    valid_df,
    invalid_df,
    analyzed_df=None,
    summaries=None,
    ai_error=None,
    summary_error=None
):

    st.title("AI Suspicious Transaction Explainer")

    st.write(
        "Upload transaction data, identify suspicious "
        "activity and review AI-generated explanations."
    )

    # Dataset information
    st.subheader("Dataset Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Valid Transactions",
        len(valid_df)
    )

    col2.metric(
        "Invalid Transactions",
        len(invalid_df)
    )

    if analyzed_df is not None:

        col3.metric(
            "Flagged Transactions",
            int(analyzed_df["is_flagged"].sum())
        )

    else:

        col3.metric(
            "Flagged Transactions",
            "Not analyzed"
        )

    # Display valid dataset
    st.subheader("Transaction Dataset")

    st.dataframe(
        valid_df,
        use_container_width=True
    )

    # Display invalid records
    if not invalid_df.empty:

        with st.expander("View Invalid Records"):

            st.dataframe(
                invalid_df,
                use_container_width=True
            )

    if analyzed_df is None:
        return

    # Calculate metrics using Pandas
    flagged_df = analyzed_df[
        analyzed_df["is_flagged"]
    ].copy()

    original_flagged_count = len(flagged_df)

    st.divider()

    st.subheader("Suspicious Transaction Analysis")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Transactions",
        len(analyzed_df)
    )

    col2.metric(
        "Flagged Transactions",
        original_flagged_count
    )

    col3.metric(
        "Not Flagged",
        int((~analyzed_df["is_flagged"]).sum())
    )

    col4.metric(
        "High Risk",
        int((flagged_df["risk_level"] == "High").sum())
    )

    # Risk distribution
    st.subheader("Risk Distribution")

    risk_counts = (
        flagged_df["risk_level"]
        .value_counts()
        .reindex(["Low", "Medium", "High"], fill_value=0)
    )

    st.bar_chart(risk_counts)

    # Filter transactions
    st.subheader("Filter Suspicious Transactions")

    risk_options = [
        "All",
        "Low",
        "Medium",
        "High"
    ]

    selected_risk = st.selectbox(
        "Select Risk Level",
        risk_options
    )

    if selected_risk == "All":

        filtered_df = flagged_df.copy()

    else:

        filtered_df = flagged_df[
            flagged_df["risk_level"] == selected_risk
        ].copy()

    st.write(
        f"Showing {len(filtered_df)} flagged transactions"
    )

    display_columns = [
        "txn_id",
        "customer_id",
        "timestamp",
        "amount",
        "city",
        "home_city",
        "triggered_rules",
        "rule_count",
        "risk_level",
        "ai_explanation",
        "reviewer_note"
    ]

    available_columns = [
        col for col in display_columns
        if col in filtered_df.columns
    ]

    st.dataframe(
        filtered_df[available_columns],
        use_container_width=True
    )

    # Daily AI summary
    st.divider()

    st.subheader("Daily Activity Summary")

    if summary_error:

        st.warning(summary_error)

    if summaries:

        for date, summary in summaries.items():

            with st.expander(date):

                st.write(summary)

    elif flagged_df.empty:

        st.info(
            "No flagged transactions are available for a summary."
        )

    else:

        st.info(
            "Daily summary is unavailable. "
            "Please review the transaction table."
        )

    # AI error
    if ai_error:

        st.warning(
            f"Some AI explanations may be unavailable: {ai_error}"
        )

    # Download report
    st.divider()

    st.subheader("Download Review Report")

    csv_data = filtered_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Review CSV",
        data=csv_data,
        file_name="suspicious_transaction_review.csv",
        mime="text/csv"
    )
