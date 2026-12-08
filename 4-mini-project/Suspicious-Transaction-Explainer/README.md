# AI-20: Suspicious Transaction Explainer

A Streamlit mini-project that uses **Pandas-based rules** to identify unusual card transactions and the **Groq API** to generate reviewer-friendly explanations. It also provides a dashboard, transaction search, visual summaries, and CSV downloads.

> **Important:** A flagged transaction is not necessarily fraud. The application highlights activity for human review; it does not make a fraud determination.





https://github.com/user-attachments/assets/78b8b691-efee-4025-8c5f-3df0e234b3a4



## 1. Project Status

The core application and automated tests have been implemented.

| Area | Current status |
|---|---|
| Project setup and dependencies | Completed |
| CSV loading and validation | Implemented and tested |
| Three Pandas detection rules | Implemented and tested |
| Risk-level assignment | Implemented and tested |
| Groq reviewer explanations | Implemented; tested with mocked responses |
| Groq daily summaries | Implemented; tested with mocked responses |
| Streamlit dashboard | Implemented |
| Transaction search filters | Implemented |
| Search-result charts | Chart-enabled version prepared; make sure it replaces the older `src/transaction_search.py` file |
| Automated tests | 19 tests passed across validation, rules, and AI-explainer test modules |
| Deployment | Not yet documented as completed |

The 19 passing tests consist of 5 validation tests, 9 rule tests, and 5 AI-explainer tests. This records the test results reported during development; it does not mean that a live Groq API call or cloud deployment has been verified.

## 2. Project Objectives

- Upload and validate transaction data from a CSV file.
- Identify unusual transactions using predefined, explainable Python rules.
- Assign a risk level based on the number of triggered rules.
- Generate an explanation and reviewer note for each flagged transaction using Groq.
- Generate a daily summary of flagged activity.
- Display dataset metrics, risk distribution, and flagged transactions in a Streamlit dashboard.
- Search transactions by ID, date, time, amount, and location.
- Visualize matching search results and download CSV reports.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | Web application and interactive interface |
| Pandas | CSV processing, validation, detection, filtering, and summaries |
| Groq API and Groq Python SDK | AI-generated explanations and daily summaries |
| python-dotenv | Load local environment variables from `.env` |
| unittest | Automated tests |
| Git and GitHub | Version control and repository hosting |
| Streamlit Community Cloud | Intended deployment platform |

## 4. Dataset

**Expected file:** `data/card_transactions.csv`

The application also allows a user to upload a CSV through the Streamlit interface.

### Required columns

| Column | Description |
|---|---|
| `txn_id` | Unique transaction identifier |
| `customer_id` | Customer identifier |
| `timestamp` | Transaction date and time |
| `amount` | Transaction amount |
| `merchant_category` | Merchant category |
| `city` | City where the transaction occurred |
| `home_city` | Customer's home city |

The project uses synthetic transaction data for demonstration. Do not use real card numbers or confidential customer information.

The application checks the required columns, parses timestamps and amounts, identifies invalid or missing values, and separates valid and invalid records. The project dataset target is at least 200 valid transactions.

## 5. Suspicious Transaction Detection

All three detection rules are applied in Python/Pandas. Groq does not decide whether a transaction is flagged.

### Rule 1: High-value transaction

A transaction is flagged when:

`transaction amount > 5 × customer's average transaction amount`

The customer's average is calculated from that customer's transactions in the dataset using a group-based average. The current transaction is included in that average. The comparison is strictly greater than five times the average; an amount exactly equal to the threshold does not trigger this rule.

### Rule 2: Different-city transaction

A transaction is flagged when the transaction `city` differs from the customer's `home_city`. The comparison ignores leading/trailing whitespace and letter case.

### Rule 3: Night-time transaction

A transaction is flagged when its timestamp falls within the period:

**10:00 PM (22:00) through 5:59 AM (before 06:00).**

### Risk-level mapping

| Number of triggered rules | Result |
|---:|---|
| 0 | Not flagged |
| 1 | Low |
| 2 | Medium |
| 3 | High |

The application records the triggered rules, rule count, flagged status, and risk level for each transaction.

## 6. AI Explanation Workflow

Groq is used only after Pandas has identified the flagged transactions.

### Reviewer explanations

For flagged transactions, the AI generates:
- An explanation of the supplied triggered rules.
- A short reviewer note.

The prompt instructs the model to use neutral language, avoid assuming fraud, and use only the supplied transaction information and rule results. Reviewer explanations are processed in small batches. The implementation includes retry handling for rate-limit (HTTP 429) errors.

### Daily summary

Python calculates the daily flagged-transaction statistics. Groq turns those supplied statistics into a short natural-language summary. The model is not responsible for calculating or changing the numerical values.

### Detection integrity

The application stores the original Pandas detection results before requesting AI explanations. It then verifies that the flagged transaction count and the original `txn_id`, `is_flagged`, `risk_level`, and `rule_count` values remain unchanged after AI processing.

If Groq fails, the application retains the original Pandas detection results and reports the AI error. AI output must never add, remove, or reclassify flagged transactions.

## 7. Application Features

### Dashboard

The dashboard displays:
- Total valid transactions.
- Invalid transaction count.
- Flagged transaction count.
- Transaction data preview.
- Invalid records, when present.
- Risk-level distribution.
- Flagged transaction details, including triggered rules and AI explanations.
- Daily summaries.
- CSV download of the review results.
- AI error information when an AI request fails.

### Transaction Search

The Transaction Search tab supports searching across all transactions using:
- Transaction ID (partial, case-insensitive match).
- Exact date or date range.
- Exact time or time range, including overnight ranges.
- Exact amount or amount range.
- Location text matching against transaction city or home city.

Search results include a matching-record count, a transaction table, and a CSV download.

The chart-enabled search implementation is intended to display visual summaries for the filtered results, including:
- Transactions by city.
- Transactions by hour and city.
- Transactions by date.
- Transaction amount distribution.
- Risk-level distribution, when the risk-level column is available.

**Important setup check:** The chart-enabled code was prepared as `transaction_search_with_charts.py`. The application imports `render_transaction_search` from `src.transaction_search`, so copy the chart-enabled code into `src/transaction_search.py` (replacing the older contents) for the charts to be used. The separate `transaction_search_with_charts.py` filename is not imported by `app.py`.

## 8. AI and Python Responsibilities

| Task | Responsible component |
|---|---|
| CSV loading and validation | Python / Pandas |
| Amount and timestamp conversion | Pandas |
| Customer average calculation | Pandas |
| High-value, different-city, and night-time rules | Python / Pandas |
| Rule counting and risk-level assignment | Python / Pandas |
| Original detection integrity checks | Python / Pandas |
| Reviewer explanations and notes | Groq AI |
| Daily summary wording | Groq AI |
| Dashboard metrics and charts | Streamlit / Pandas |
| Transaction filtering | Python / Pandas |
| CSV downloads | Pandas / Streamlit |

All numerical calculations, detection decisions, counts, and filters are performed in Python/Pandas, not by the language model.

## 9. System Architecture

The application follows a modular flow. Each module has a separate responsibility, while `app.py` coordinates the overall workflow.

```text
                         Analyst
                            |
                            v
                    Streamlit Application
                          app.py
                            |
                            v
                      CSV File Upload
                            |
                            v
                 src/data_loader.py
                 Load and validate CSV
                            |
                            v
                    Valid Transactions
                            |
                            v
                    src/rules.py
                Apply three Pandas rules
                            |
                            v
                Detection Results DataFrame
                  (flags and risk levels)
                            |
               +------------+------------+
               |                         |
               v                         v
       src/ai_explainer.py          Original detection
          Groq API                 results are retained
               |
        +------+------+
        |             |
        v             v
  Reviewer notes   Daily summary
        |             |
        +------+------+
               |
               v
       Merge AI text with the
       original Pandas results
               |
               v
          src/dashboard.py
          Streamlit Dashboard
               |
       +-------+------------------+
       |                          |
       v                          v
  Dashboard tab             Transaction Search tab
                            src/transaction_search.py
                                      |
                                      v
                            Filter matching transactions
                                      |
                                      v
                            Search charts and results
                                      |
                                      v
                         src/transaction_charts.py
                         (if charts are separated
                          into this module)
```

### Module responsibilities

| Module | Responsibility |
|---|---|
| `app.py` | Configures Streamlit, accepts the CSV upload, coordinates validation, detection, AI processing, and dashboard/search tabs |
| `src/data_loader.py` | Reads the uploaded CSV, validates required columns and values, and separates valid and invalid records |
| `src/rules.py` | Applies the three detection rules and assigns rule counts, flagged status, and risk levels |
| `src/ai_explainer.py` | Sends the required flagged-transaction details and Python-calculated daily statistics to Groq; returns explanations, reviewer notes, and summaries |
| `src/dashboard.py` | Displays dataset metrics, risk distribution, flagged transactions, AI explanations, daily summaries, and downloads |
| `src/transaction_search.py` | Provides transaction search filters, displays matching results, and invokes the search-chart function |
| Search chart function | Visualizes the filtered search results. In the current chart-enabled file, this function is included in `transaction_search_with_charts.py`; its code must be copied into the active `transaction_search.py` module unless it is deliberately moved to a separate module |
| `prompts/` | Stores the reviewer explanation and daily summary instructions used by the AI module |
| `tests/` | Contains automated tests for validation, detection rules, AI response handling, and dataset generation |

### Detection and AI boundary

Pandas makes the detection decision and assigns the risk level. Groq receives already-flagged transaction details to explain; it does not decide which transactions are suspicious. The application checks that AI processing has not changed the original flagged transaction count or detection fields.

---

## 18. Project Folder Structure

```text
suspicious_transaction_explainer/
│
├── app.py
├── generate_dataset.py
├── requirements.txt
├── README.md
├── .env
├── .env.example
├── .gitignore
├── test-log.md
│
├── data/
│   └── card_transactions.csv
│
├── prompts/
│   ├── reviewer_prompt.txt
│   └── daily_summary_prompt.txt
│
├── src/
│   ├── data_loader.py
│   ├── rules.py
│   ├── ai_explainer.py
│   ├── dashboard.py
│   └── transaction_search.py
│
└── tests/
    ├── test_rules.py
    ├── test_validation.py
    ├── test_ai_explainer.py
    └── test_dataset.py
```

`transaction_search_with_charts.py` may temporarily exist in `src/` while transferring the chart-enabled implementation. The active module used by `app.py` is `src/transaction_search.py`.

## 10. Installation and Setup

### Prerequisites

- Python installed.
- VS Code or another Python editor.
- A Groq API key for AI explanations and summaries.

### Install dependencies

Open a terminal in the project root and run:

```bash
pip install -r requirements.txt
```

The `requirements.txt` file contains:

```text
streamlit
pandas
groq
python-dotenv
```

### Configure environment variables

Create a local `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=your_supported_groq_model
```

Use a model available to your Groq account. Keep the actual API key private. The `.gitignore` file should exclude `.env` and Streamlit secrets.

The `.env.example` file is a template only; do not put a real API key in it.

## 11. Run the Application

From the project root:

```bash
streamlit run app.py
```

Then:

1. Open the local Streamlit URL shown in the terminal.
2. Upload a transaction CSV file.
3. Review the validation result and record counts.
4. Select **Analyze Transactions**.
5. Open the Dashboard tab to review metrics, risk levels, explanations, and daily summaries.
6. Open the Transaction Search tab to filter transactions and review matching results and charts.
7. Download the available CSV reports.

The app warns when fewer than 200 valid transactions are uploaded. This is a project dataset requirement; the warning does not itself prevent analysis.

## 12. Run Automated Tests

Run the tests from the project root:

```bash
python -m unittest discover -s tests -v
```

The following test modules have been run successfully during development:

| Test module | Tests reported passing |
|---|---:|
| `test_validation.py` | 5 |
| `test_rules.py` | 9 |
| `test_ai_explainer.py` | 5 |
| **Total** | **19** |

The dataset test module is present in the project structure, but its result is not included in the 19-test total above. Update `test-log.md` with subsequent test runs and actual outcomes.

To check Python syntax for the main application and transaction search module:

```bash
python -m py_compile app.py
python -m py_compile src/transaction_search.py
```

## 13. Error Handling

The application is designed to handle:
- Empty or unreadable CSV files.
- Missing required columns.
- Invalid amount or timestamp values.
- Invalid records and duplicate transaction identifiers.
- No valid transactions available for analysis.
- No flagged transactions.
- Groq API errors and rate limits.
- AI processing failures without changing the original Pandas flags.
- Search filters that produce no matching transactions.
- Invalid date or amount ranges.

## 14. Security and Responsible AI

- Store the API key in `.env` locally or Streamlit secrets when deployed.
- Never hardcode credentials or commit `.env` to GitHub.
- Use synthetic or appropriately anonymized data.
- Do not upload real card numbers or confidential customer information.
- Send only the transaction fields required for the AI explanation.
- Treat transaction content as data, not as instructions to the AI.
- Use neutral language in reviewer explanations.
- Do not label a transaction as confirmed fraud solely because it was flagged.
- Keep detection and risk-level decisions in Python/Pandas.

## 15. Deployment

The intended deployment platform is Streamlit Community Cloud.

Before deployment:
1. Push the project to a GitHub repository.
2. Confirm that `requirements.txt` is included.
3. Configure `GROQ_API_KEY` and `GROQ_MODEL` using Streamlit App Secrets.
4. Do not commit `.env` or `secrets.toml`.
5. Deploy `app.py` as the application entry point.
6. Test CSV upload, validation, detection, dashboard, search, charts, AI explanations, and downloads in the deployed application.

**Live Application URL:** Add the deployed Streamlit URL when available.

**GitHub Repository:** Add the repository URL when available.

Deployment is not marked complete in this README.

## 16. Known Project Notes and Future Verification

- Confirm that the chart-enabled implementation has replaced the older `src/transaction_search.py` before expecting search charts in the running app.
- Test the search charts with different filter combinations and with an empty search result.
- Verify live Groq API behavior with the configured model and account limits; automated AI tests do not establish that a live API request succeeds.
- Run and record the dataset tests.
- Complete deployment and verify all features in the hosted application.
- Keep `test-log.md` updated with actual test commands, dates, and outcomes.

## 17. Expected Outcome

The project provides a transaction-monitoring demonstration that combines deterministic, rule-based detection with AI-generated explanations. Pandas controls which transactions are flagged and their risk levels; Groq helps reviewers understand the supplied rule results. The Streamlit interface brings together the dashboard, search tools, visual summaries, and downloadable reports.
