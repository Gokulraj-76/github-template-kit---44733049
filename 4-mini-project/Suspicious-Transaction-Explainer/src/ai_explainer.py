import os
import json
import re
import time
from pathlib import Path

import pandas as pd
from groq import Groq
from dotenv import load_dotenv


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

PROMPT_DIR = BASE_DIR / "prompts"

# Groq request settings
BATCH_SIZE = 2
MAX_RATE_LIMIT_RETRIES = 3
BATCH_DELAY_SECONDS = 1


def load_prompt(filename):

    prompt_path = PROMPT_DIR / filename

    if not prompt_path.exists():
        raise FileNotFoundError(
            f"Prompt file not found: {filename}"
        )

    return prompt_path.read_text(encoding="utf-8")


def get_groq_client():

    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing in .env")

    if not model:
        raise ValueError("GROQ_MODEL is missing in .env")

    client = Groq(api_key=api_key)

    return client, model


def _get_retry_delay(error, attempt):

    # Prefer the retry duration supplied by Groq's response headers
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", {}) or {}

    retry_after = headers.get("retry-after")

    if retry_after:
        try:
            return max(1.0, float(retry_after) + 1.0)
        except (TypeError, ValueError):
            pass

    # Groq may include a message such as:
    # "Please try again in 3.09s"
    match = re.search(
        r"try again in\s+(\d+(?:\.\d+)?)\s*s",
        str(error),
        flags=re.IGNORECASE
    )

    if match:
        return max(1.0, float(match.group(1)) + 1.0)

    # Fallback: exponential backoff
    return min(4 * (2 ** attempt), 30)


def _create_chat_completion_with_retry(
    client,
    model,
    messages,
    max_retries=MAX_RATE_LIMIT_RETRIES,
    **kwargs
):

    for attempt in range(max_retries + 1):

        try:
            return client.chat.completions.create(
                model=model,
                messages=messages,
                **kwargs
            )

        except Exception as error:

            status_code = getattr(error, "status_code", None)

            # Retry only rate-limit errors. Other errors should be
            # reported immediately instead of being hidden.
            if status_code != 429 or attempt >= max_retries:
                raise

            delay = _get_retry_delay(error, attempt)

            time.sleep(delay)

    raise RuntimeError("Groq request failed after retry attempts.")


def parse_json_response(response_text):

    response_text = response_text.strip()

    if response_text.startswith("```"):
        response_text = response_text.replace(
            "```json", ""
        ).replace("```", "").strip()

    start = response_text.find("{")
    end = response_text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("AI did not return valid JSON.")

    json_text = response_text[start:end + 1]

    try:
        return json.loads(json_text)

    except json.JSONDecodeError as e:
        raise ValueError(
            f"Groq returned malformed JSON: {e}. "
            "Please try again."
        )


def generate_reviewer_notes(flagged_df):

    result_df = flagged_df.copy()

    if result_df.empty:
        result_df["ai_explanation"] = []
        result_df["reviewer_note"] = []
        return result_df, None

    required_columns = [
        "txn_id",
        "timestamp",
        "amount",
        "merchant_category",
        "city",
        "home_city",
        "triggered_rules",
        "risk_level"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in result_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns for AI explanation: {missing_columns}"
        )

    # Prepare only necessary transaction information
    transactions = []

    for _, row in result_df.iterrows():

        transactions.append({
            "txn_id": str(row["txn_id"]),
            "timestamp": str(row["timestamp"]),
            "amount": float(row["amount"]),
            "merchant_category": str(row["merchant_category"]),
            "city": str(row["city"]),
            "home_city": str(row["home_city"]),
            "triggered_rules": row["triggered_rules"],
            "risk_level": str(row["risk_level"])
        })

    # Fallback explanation
    fallback_explanation = (
        "AI explanation unavailable. "
        "Please review the triggered rules manually."
    )

    result_df["ai_explanation"] = fallback_explanation

    result_df["reviewer_note"] = (
        "Manual review required because AI explanation is unavailable."
    )

    try:

        client, model = get_groq_client()

        system_prompt = load_prompt(
            "reviewer_prompt.txt"
        )

        # Process transactions in smaller batches to reduce token use
        batch_size = BATCH_SIZE

        batch_errors = []

        for start in range(0, len(transactions), batch_size):

            batch = transactions[start:start + batch_size]

            batch_ids = {
                transaction["txn_id"]
                for transaction in batch
            }

            try:

                response = _create_chat_completion_with_retry(
                    client=client,
                    model=model,
                    messages=[
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": json.dumps(
                                {"transactions": batch},
                                default=str
                            )
                        }
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": "transaction_reviews",
                            "strict": True,
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "reviews": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "txn_id": {
                                                    "type": "string"
                                                },
                                                "explanation": {
                                                    "type": "string"
                                                },
                                                "reviewer_note": {
                                                    "type": "string"
                                                }
                                            },
                                            "required": [
                                                "txn_id",
                                                "explanation",
                                                "reviewer_note"
                                            ],
                                            "additionalProperties": False
                                        }
                                    }
                                },
                                "required": ["reviews"],
                                "additionalProperties": False
                            }
                        }
                    },
                    temperature=0.2
                )

                response_text = (
                    response.choices[0].message.content
                )

                if not response_text:
                    raise ValueError(
                        "Groq returned an empty response."
                    )

                ai_data = json.loads(response_text)

                reviews = ai_data.get("reviews")

                if not isinstance(reviews, list):
                    raise ValueError(
                        "Invalid AI reviews format."
                    )

                review_mapping = {}

                for review in reviews:

                    if not isinstance(review, dict):
                        continue

                    txn_id = str(review.get("txn_id", ""))

                    explanation = review.get("explanation")
                    reviewer_note = review.get("reviewer_note")

                    if (
                        txn_id in batch_ids
                        and txn_id not in review_mapping
                        and isinstance(explanation, str)
                        and isinstance(reviewer_note, str)
                        and explanation.strip()
                        and reviewer_note.strip()
                    ):

                        review_mapping[txn_id] = {
                            "ai_explanation": explanation.strip(),
                            "reviewer_note": reviewer_note.strip()
                        }

                # Update only explanation columns
                for index, row in result_df.iterrows():

                    txn_id = str(row["txn_id"])

                    if txn_id in review_mapping:

                        result_df.at[index, "ai_explanation"] = (
                            review_mapping[txn_id]["ai_explanation"]
                        )

                        result_df.at[index, "reviewer_note"] = (
                            review_mapping[txn_id]["reviewer_note"]
                        )

                # Keep the request rate lower between successful batches
                if start + batch_size < len(transactions):
                    time.sleep(BATCH_DELAY_SECONDS)

            except Exception as e:

                batch_errors.append(
                    f"Batch {start // batch_size + 1}: {e}"
                )

        if batch_errors:

            error_message = (
                "Some AI explanation batches failed: "
                + "; ".join(batch_errors)
            )

            return result_df, error_message

        return result_df, None

    except Exception as e:

        error_message = f"Groq explanation failed: {e}"

        return result_df, error_message


def generate_daily_summary(flagged_df):

    if flagged_df.empty:
        return {}, None

    try:

        client, model = get_groq_client()

        system_prompt = load_prompt(
            "daily_summary_prompt.txt"
        )

        # Calculate daily statistics using Pandas
        df = flagged_df.copy()

        df["date"] = pd.to_datetime(
            df["timestamp"]
        ).dt.strftime("%Y-%m-%d")

        daily_statistics = []

        for date, group in df.groupby("date"):

            rule_counts = {
                "high_value": int(
                    group["high_amount_flag"].sum()
                ),
                "different_city": int(
                    group["different_city_flag"].sum()
                ),
                "night_time": int(
                    group["night_time_flag"].sum()
                )
            }

            risk_counts = {
                str(level): int(count)
                for level, count in
                group["risk_level"].value_counts().items()
            }

            daily_statistics.append({
                "date": date,
                "flagged_transaction_count": int(len(group)),
                "rule_counts": rule_counts,
                "risk_counts": risk_counts
            })

        response = _create_chat_completion_with_retry(
            client=client,
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": json.dumps({
                        "daily_statistics": daily_statistics
                    })
                }
            ],
            temperature=0.2
        )

        response_text = response.choices[0].message.content

        if not response_text:
            raise ValueError("Groq returned an empty summary.")

        ai_data = parse_json_response(response_text)

        summaries = ai_data.get("summaries")

        if not isinstance(summaries, list):
            raise ValueError("Invalid AI summary format.")

        expected_dates = {
            item["date"] for item in daily_statistics
        }

        summary_mapping = {}

        for item in summaries:

            if not isinstance(item, dict):
                continue

            date = item.get("date")
            summary = item.get("summary")

            if (
                date in expected_dates
                and date not in summary_mapping
                and isinstance(summary, str)
                and summary.strip()
            ):

                summary_mapping[date] = summary.strip()

        # Keep a fallback for missing AI summaries
        for item in daily_statistics:

            date = item["date"]

            if date not in summary_mapping:

                summary_mapping[date] = (
                    f"{item['flagged_transaction_count']} "
                    "transactions were flagged. "
                    "Please review the calculated daily statistics."
                )

        return summary_mapping, None

    except Exception as e:

        return {}, f"Groq daily summary failed: {e}"
