import asyncio, os, time, json, logging
from contextlib import nullcontext
import jwt
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from engine import score

app = FastAPI(title="Fraud Detection AI System", version="1.0")
slots = asyncio.Semaphore(4)
trace = None
if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
    from langfuse import get_client

    trace = get_client()


class Batch(BaseModel):
    csv_text: str = Field(min_length=1, max_length=2_000_000)


def authorize(auth: HTTPAuthorizationCredentials = Depends(HTTPBearer())):
    key = os.environ.get("FRAUD_SECRET", "")
    if len(key) < 32:
        raise HTTPException(503, "Set a strong signing secret")
    try:
        payload = jwt.decode(
            auth.credentials,
            key,
            algorithms=["HS256"],
            audience="fraud-api",
            options={"require": ["exp", "sub"]},
        )
        if payload["sub"] != "batch-review":
            raise HTTPException(403)
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired token")


@app.get("/health")
def health():
    return {"status": "ready"}


@app.post("/batch", dependencies=[Depends(authorize)])
async def batch(body: Batch):
    start = time.perf_counter()
    with (
        trace.start_observation(name="payment-batch")
        if trace
        else nullcontext() as span
    ):
        try:
            async with slots:
                df = await asyncio.to_thread(score, body.csv_text)
                rows = json.loads(df.to_json(orient="records"))
        except (ValueError, OverflowError) as exc:
            raise HTTPException(
                422, "Check CSV structure, IDs, amounts and timestamps."
            ) from exc
        ms = (time.perf_counter() - start) * 1000
        stats = {
            "total": len(rows),
            "review": int((df.risk_pct > 0).sum()),
            "processing_ms": round(ms, 2),
        }
        logging.info("batch %s", stats)
        if span:
            span.update(metadata=stats)
        return {**stats, "rows": rows}
