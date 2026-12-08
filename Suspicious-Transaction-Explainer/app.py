

import streamlit as st
import pandas as pd
import hashlib

from src.data_loader import load_and_validate_csv
from src.rules import detect_suspicious_transactions
from src.ai_explainer import (
    generate_reviewer_notes,
    generate_daily_summary
)
from src.dashboard import render_dashboard
from src.transaction_search import render_transaction_search


# Streamlit configuration
st.set_page_config(
    page_title="Suspicious Transaction Explainer",
    page_icon="🔍",
    layout="wide"
)


# Main application
def main():

    st.title("🔍 Suspicious Transaction Explainer")

    st.write(
        "AI-powered transaction monitoring using "
        "Pandas and Groq."
    )

    st.info(
        "Upload a transaction CSV file to identify "
        "suspicious transactions and generate AI explanations."
    )

    # CSV upload
    uploaded_file = st.file_uploader(
        "Upload Transaction CSV",
        type=["csv"]
    )

    if uploaded_file is None:

        st.warning("Please upload a CSV file to continue.")
        return

    # Identify uploaded file
    file_bytes = uploaded_file.getvalue()

    file_hash = hashlib.sha256(
        file_bytes
    ).hexdigest()

    # Clear previous analysis when file changes
    if st.session_state.get("file_hash") != file_hash:

        st.session_state["file_hash"] = file_hash
        st.session_state.pop("analysis_result", None)

    # Validate CSV
    try:

        valid_df, invalid_df = load_and_validate_csv(
            uploaded_file
        )

    except Exception as e:

        st.error(f"CSV validation failed: {e}")
        return

    # Dataset requirement
    if len(valid_df) < 200:

        st.warning(
            "The project dataset should contain at least "
            "200 valid transactions. Add more valid records "
            "before your final demonstration."
        )

    # Display validation information
    st.success(
        f"CSV loaded successfully. "
        f"{len(valid_df)} valid records and "
        f"{len(invalid_df)} invalid records."
    )

    # Analyze button
    if st.button(
        "Analyze Transactions",
        type="primary",
        use_container_width=True
    ):

        if valid_df.empty:

            st.error("No valid transactions available.")
            return

        with st.spinner(
            "Detecting suspicious transactions..."
        ):

            try:

                # Step 1: Pandas detection
                detected_df = detect_suspicious_transactions(
                    valid_df
                )

                # Save original detection results
                original_flagged_count = int(
                    detected_df["is_flagged"].sum()
                )

                original_flags = detected_df[
                    [
                        "txn_id",
                        "is_flagged",
                        "risk_level",
                        "rule_count"
                    ]
                ].copy().reset_index(drop=True)

                flagged_df = detected_df[
                    detected_df["is_flagged"]
                ].copy()

                # Step 2: Groq reviewer explanations
                analyzed_flagged_df, ai_error = (
                    generate_reviewer_notes(flagged_df)
                )

                # Verify that AI did not change detection results
                if len(analyzed_flagged_df) != original_flagged_count:

                    raise ValueError(
                        "AI processing changed the flagged transaction count."
                    )

                # Combine AI explanations with original results
                analyzed_df = detected_df.copy()

                analyzed_df["ai_explanation"] = ""
                analyzed_df["reviewer_note"] = ""

                if not analyzed_flagged_df.empty:

                    analyzed_df = analyzed_df.set_index(
                        "txn_id"
                    )

                    ai_results = analyzed_flagged_df.set_index(
                        "txn_id"
                    )

                    analyzed_df.loc[
                        ai_results.index,
                        "ai_explanation"
                    ] = ai_results["ai_explanation"]

                    analyzed_df.loc[
                        ai_results.index,
                        "reviewer_note"
                    ] = ai_results["reviewer_note"]

                    analyzed_df = analyzed_df.reset_index()

                # Verify all original detection fields remain unchanged
                final_flags = analyzed_df[
                    [
                        "txn_id",
                        "is_flagged",
                        "risk_level",
                        "rule_count"
                    ]
                ].reset_index(drop=True)

                pd.testing.assert_frame_equal(
                    original_flags,
                    final_flags
                )

                # Step 3: Generate daily summary
                summaries, summary_error = (
                    generate_daily_summary(flagged_df)
                )

                # Save results in Streamlit session
                st.session_state["analysis_result"] = {
                    "analyzed_df": analyzed_df,
                    "ai_error": ai_error,
                    "summaries": summaries,
                    "summary_error": summary_error
                }

                st.success(
                    "Transaction analysis completed successfully!"
                )

            except Exception as e:

                st.error(
                    f"Transaction analysis failed: {e}"
                )

                st.session_state.pop(
                    "analysis_result",
                    None
                )

    # Display results
    analysis = st.session_state.get(
        "analysis_result"
    )

    if analysis is not None:

        st.success(
            "Original Pandas detection results "
            "verified after AI processing."
        )

        # Separate application sections
        dashboard_tab, search_tab = st.tabs(
            [
                "📊 Dashboard",
                "🔎 Transaction Search"
            ]
        )

        with dashboard_tab:

            render_dashboard(
                valid_df=valid_df,
                invalid_df=invalid_df,
                analyzed_df=analysis["analyzed_df"],
                summaries=analysis["summaries"],
                ai_error=analysis["ai_error"],
                summary_error=analysis["summary_error"]
            )

        with search_tab:

            render_transaction_search(
                analysis["analyzed_df"]
            )

    else:

        render_dashboard(
            valid_df=valid_df,
            invalid_df=invalid_df
        )


if __name__ == "__main__":
    main()
