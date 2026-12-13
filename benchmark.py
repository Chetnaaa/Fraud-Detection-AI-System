"""Run against a local server with matching FRAUD_SECRET."""

import os, time, jwt, httpx, numpy as np
from pathlib import Path

rows = Path("data/sample.csv").read_text().splitlines()
data = (
    rows[0]
    + "\n"
    + "\n".join(
        f"B{i}_" + r.replace(",A", f",B{i}_A") for i in range(100) for r in rows[1:]
    )
)
token = jwt.encode(
    {"sub": "batch-review", "exp": int(time.time()) + 120, "aud": "fraud-api"},
    os.environ["FRAUD_SECRET"],
    algorithm="HS256",
)
elapsed = []
with httpx.Client(
    trust_env=False, headers={"Authorization": "Bearer " + token}, timeout=30
) as client:
    for i in range(23):
        start = time.perf_counter()
        response = client.post("http://127.0.0.1:8000/batch", json={"csv_text": data})
        duration = time.perf_counter() - start
        response.raise_for_status()
        assert response.json()["review"] == 500
        if i >= 3:
            elapsed.append(duration)
print(
    f"20 sequential batches × 1,200 rows | p50 {np.median(elapsed) * 1000:.1f} ms | p95 {np.percentile(elapsed, 95) * 1000:.1f} ms | {24000 / sum(elapsed):,.0f} rows/s"
)
