
import pandas as pd
import io

REQUIRED_COLUMNS = [
    "txn_id",
    "customer_id",
    "timestamp",
    "amount",
    "merchant_category",
    "city",
    "home_city"
]


def load_and_validate_csv(uploaded_file):

    # Read uploaded CSV file
    try:
        file_data = uploaded_file.getvalue()

        if not file_data:
            raise ValueError("Uploaded CSV file is empty.")

        df = pd.read_csv(io.BytesIO(file_data))

    except pd.errors.EmptyDataError:
        raise ValueError("Uploaded CSV file contains no data.")

    except pd.errors.ParserError:
        raise ValueError("Invalid CSV format. Please upload a valid CSV.")

    except ValueError:
        raise

    except Exception as e:
        raise ValueError(f"Unable to read CSV file: {e}")

    # Check whether dataframe is empty
    if df.empty:
        raise ValueError("CSV file has no transaction records.")

    # Remove extra spaces from column names
    df.columns = df.columns.str.strip()

    # Check duplicate column names
    if df.columns.duplicated().any():
        raise ValueError("CSV contains duplicate column names.")

    # Check required columns
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = df.copy()

    # Store original CSV row numbers
    df["_source_row"] = df.index + 2

    # Clean text columns
    text_columns = [
        "txn_id",
        "customer_id",
        "merchant_category",
        "city",
        "home_city"
    ]

    for col in text_columns:
        df[col] = df[col].astype("string").str.strip()

    # Convert amount into numeric format
    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="coerce"
    )

    # Convert timestamp into datetime format
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    # Identify duplicate transaction IDs
    duplicate_ids = df["txn_id"].duplicated(keep=False)

    # Collect validation errors
    validation_errors = []

    for index, row in df.iterrows():

        errors = []

        # Check missing required values
        for col in REQUIRED_COLUMNS:

            if pd.isna(row[col]) or row[col] == "":
                errors.append(f"Missing value in {col}")

        # Check amount
        if pd.isna(row["amount"]):
            errors.append("Invalid transaction amount")

        # Check timestamp
        if pd.isna(row["timestamp"]):
            errors.append("Invalid timestamp")

        # Check unique transaction ID
        if duplicate_ids.loc[index]:
            errors.append("Duplicate transaction ID")

        validation_errors.append(errors)

    # Separate valid and invalid records
    df["validation_errors"] = validation_errors

    valid_df = df[
        df["validation_errors"].apply(len) == 0
    ].copy()

    invalid_df = df[
        df["validation_errors"].apply(len) > 0
    ].copy()

    # Remove internal validation columns from valid data
    valid_df = valid_df.drop(
        columns=["validation_errors", "_source_row"]
    )

    # Return valid and invalid records
    return valid_df, invalid_df
