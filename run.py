import sys, os, secrets, subprocess, time, httpx
from pathlib import Path

os.chdir(Path(__file__).parent)
os.environ.setdefault("FRAUD_SECRET", secrets.token_urlsafe(48))
host = "0.0.0.0" if os.getenv("CONTAINER") else "127.0.0.1"
api = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "api:app", "--host", host, "--port", "8000"]
)
try:
    for _ in range(80):
        if api.poll() is not None:
            raise RuntimeError("API failed to start")
        try:
            if httpx.get(
                "http://127.0.0.1:8000/health", trust_env=False, timeout=1
            ).is_success:
                break
        except httpx.RequestError:
            pass
        time.sleep(0.2)
    else:
        raise RuntimeError("API startup timeout")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "dashboard.py",
            "--server.address",
            host,
            "--server.headless=true",
            "--browser.gatherUsageStats=false",
        ],
        check=True,
    )
finally:
    api.terminate()
    api.wait()
