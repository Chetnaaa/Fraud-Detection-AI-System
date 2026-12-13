import os, time
from pathlib import Path
import streamlit as st
import jwt, httpx, pandas as pd

st.set_page_config(
    page_title="Fraud Detection AI System", page_icon="🔎", layout="wide"
)
st.caption("PAYMENTS   /   E-COMMERCE     •     RULE-BASED DEMO")
st.title("Transaction review")
st.write("Check a batch of payments for high amounts and rapid repeat purchases.")
sample = Path("data/sample.csv").read_bytes()
with st.sidebar:
    st.header("Batch settings")
    file = st.file_uploader("UTF-8 CSV · synthetic data only", type="csv")
    st.download_button("Download sample CSV", sample, "sample.csv", "text/csv")
    st.divider()
    st.subheader("Review rules")
    st.write("**+50 points** · ₹50,000 or more")
    st.write("**+50 points** · Same account pays again within 10 minutes")
    st.info(
        "One match triggers review. The percentage shows the share of rules matched, not fraud probability."
    )
    st.caption("Each batch starts with empty account history.")
try:
    data = (file.getvalue() if file else sample).decode("utf-8-sig")
except UnicodeDecodeError:
    st.error("Upload a UTF-8 file.")
    st.stop()
st.caption(file.name if file else "Sample batch · simulated payments")
if st.button("Analyze batch", type="primary"):
    st.session_state.pop("result", None)
    token = jwt.encode(
        {"sub": "batch-review", "aud": "fraud-api", "exp": int(time.time()) + 120},
        os.environ["FRAUD_SECRET"],
        algorithm="HS256",
    )
    try:
        r = httpx.post(
            "http://127.0.0.1:8000/batch",
            json={"csv_text": data},
            headers={"Authorization": "Bearer " + token},
            trust_env=False,
            timeout=30,
        )
        r.raise_for_status()
        st.session_state.result = data, r.json()
    except httpx.HTTPStatusError as e:
        st.error(
            "Batch rejected. Check headers, unique transaction IDs, positive amounts, timestamps and file size."
            if e.response.status_code == 422
            else "API authorization or server error."
        )
    except httpx.RequestError:
        st.error("Cannot reach FastAPI. Start both services with run.py.")
if "result" not in st.session_state or st.session_state.result[0] != data:
    st.dataframe(
        pd.read_csv("data/sample.csv").head()
        if not file
        else pd.DataFrame({"CSV preview": data.splitlines()[:5]}),
        hide_index=True,
    )
    st.stop()
res = st.session_state.result[1]
df = pd.DataFrame(res["rows"])
for col, label, value in zip(
    st.columns(4),
    ["Payments", "For review", "Both rules", "Processing time"],
    [
        res["total"],
        res["review"],
        int((df.risk_pct == 100).sum()),
        str(res["processing_ms"]) + " ms",
    ],
):
    col.metric(label, value)
st.subheader("Reasons across the batch")
st.bar_chart(df.reasons.value_counts(), horizontal=True, height=205, color="#008678")
selected = st.radio("View", ["Review", "All", "Clear"], horizontal=True)
view = df if selected == "All" else df[df.decision == selected]
st.dataframe(
    view,
    hide_index=True,
    column_config={
        "risk_pct": st.column_config.ProgressColumn(
            "Risk score", min_value=0, max_value=100, format="%d%%"
        )
    },
)
st.download_button(
    "Export current view", view.to_csv(index=False), "decisions.csv", "text/csv"
)
