# Fraud Detection AI System

A personal e-commerce project by [Chetna Srivastava](https://github.com/Chetnaaa). Upload a payment batch and see which transactions need review, what triggered each flag and how long the batch took to process. The scoring engine uses two deterministic rules and no trained model.

## Try the sample

Use Python 3.12. From the extracted directory on macOS run `bash start.command`. Alternatively run `docker compose up --build` or install `requirements.txt` in a virtual environment and run `python run.py`.

Open [Streamlit](http://127.0.0.1:8501) and click **Analyze batch**. The [sample](data/sample.csv) contains 12 fictional payments. Five enter review. Select **All** to inspect the other seven, or download a filtered CSV. Press Control+C to stop.

| Example | Evidence | Score | Decision |
|---|---|---:|---|
| T002 | Exactly ₹50,000 | 50% | Review |
| T004 | ₹85,000 six minutes after T001 on A01 | 100% | Review |
| T006 | A03 repeats at exactly ten minutes | 50% | Review |
| T008 | A04 repeats after ten minutes and one second, below ₹50,000 | 0% | Clear |

Each matched rule adds 50 points. The percentage expresses the share of rules matched and cannot estimate the probability of fraud. No real payments are blocked. Change LIMIT and WINDOW in engine.py to experiment and update the interface labels and tests accordingly.

## Architecture

```mermaid
flowchart TD
 A[Streamlit CSV upload] --> B[FastAPI and JWT]
 B --> C[AsyncIO worker thread]
 C --> D[Pandas validation and UTC sorting]
 D --> E[Previous payment per account]
 E --> F[NumPy rules and scores]
 F --> G[Review table and CSV export]
 F --> H[Optional Langfuse batch metrics]
```

Each request is independent. There is no database, queue or cross-batch history. Pandas sorts payments chronologically with file order breaking ties. Comparing the immediately preceding payment for the same account detects whether any earlier payment is within the inclusive ten-minute window. Only the later payment receives the repeat flag. Equal timestamps count as repeats. AsyncIO limits concurrent scoring jobs to four per process.

## API and input

POST /batch accepts a JSON object with a csv_text string containing a UTF-8 CSV. Use unique transaction_id, account_id, timestamp with ISO 8601 timezone and positive amount in INR with up to two decimals. Identifiers start with an ASCII letter or digit and allow underscores and hyphens. Limit 10,000 rows and two million characters. Invalid batches return HTTP 422. Results contain total, review, processing_ms and rows with UTC timestamps, previous_gap_seconds, risk_pct, decision and reasons.

[Interactive API reference](http://127.0.0.1:8000/docs). The dashboard signs short-lived service tokens locally. To call the API separately, export a secret before launching the server, then run the benchmark in the same shell environment.

```bash
export FRAUD_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python -m uvicorn api:app &
api_pid=$!
# Wait until the server reports startup complete
python benchmark.py
kill "$api_pid"
```

The benchmark demonstrates JWT creation and an authenticated request. Without an explicit secret the launcher generates an ephemeral key. The dashboard has no user login. Keep it on localhost and use synthetic payments only.

## Verification

Run `python -m unittest -v` after installing dependencies. Seven tests cover the amount and time thresholds, combined scoring, input order, duplicates, bad inputs, account isolation and API validation including expired tokens.

Local Python 3.12 benchmark with Uvicorn, a persistent HTTP client and Langfuse disabled. Three warm-ups preceded 20 sequential requests of 1,200 synthetic rows each. The client measured **59.9 ms median** and **90.6 ms p95 per batch**, with **18,596 rows/second** across timed HTTP requests. Each response was checked for 500 review flags. This measures local batch performance including HTTP transfer. Deployment performance will vary. No verified fraud labels are available for precision, recall, accuracy or F1.

## Optional monitoring

Set LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY and LANGFUSE_BASE_URL in the process environment before starting. The payment-batch observation records aggregate counts and processing time. Keep credentials out of Git. Streamlit keeps the latest result in session memory. The sample contains no customer records.
