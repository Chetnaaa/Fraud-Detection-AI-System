"""Stateless batch scoring. No decisions about real payments."""

import io
import pandas as pd
import numpy as np

LIMIT = 50000
WINDOW = 10
MAX_ROWS = 10000
FIELDS = ["transaction_id", "account_id", "timestamp", "amount"]


def score(csv_text):
    df = pd.read_csv(
        io.StringIO(csv_text), dtype=str, keep_default_na=False, nrows=MAX_ROWS + 1
    )
    if df.empty or len(df) > MAX_ROWS or not set(FIELDS) <= set(df):
        raise ValueError("Provide 1–10,000 rows with " + ", ".join(FIELDS))
    df = df[FIELDS].apply(lambda col: col.str.strip())
    for col in FIELDS[:2]:
        if not df[col].str.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}").all():
            raise ValueError("Invalid identifier in " + col)
    if df.transaction_id.duplicated().any():
        raise ValueError("Duplicate transaction_id. Check for a repeated export.")
    if not df.amount.str.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,2})?").all():
        raise ValueError("Use positive INR amounts with up to two decimal places.")
    df.amount = pd.to_numeric(df.amount)
    if (df.amount <= 0).any():
        raise ValueError("Amounts must be positive.")
    if not df.timestamp.str.contains(r"T\d\d:\d\d.*(?:Z|[+-]\d\d:\d\d)$").all():
        raise ValueError("Use ISO 8601 timestamps with a UTC offset or Z.")
    df.timestamp = pd.to_datetime(
        df.timestamp, utc=True, format="ISO8601", errors="coerce"
    )
    if df.timestamp.isna().any():
        raise ValueError("Invalid date or time.")
    df = df.sort_values("timestamp", kind="stable")
    gap = df.groupby("account_id").timestamp.diff()
    high = df.amount.ge(LIMIT)
    repeat = gap.le(pd.Timedelta(minutes=WINDOW))
    df["previous_gap_seconds"] = gap.dt.total_seconds().round(3)
    df["risk_pct"] = np.add(high.astype(int) * 50, repeat.astype(int) * 50)
    df["decision"] = np.where(df.risk_pct > 0, "Review", "Clear")
    df["reasons"] = np.select(
        [high & repeat, high, repeat],
        ["High amount + repeat", "High amount", "Repeat within 10 min"],
        default="No rule matched",
    )
    df.timestamp = df.timestamp.map(lambda v: v.isoformat())
    return df
