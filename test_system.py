import unittest, time, jwt
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
from engine import score

sample = Path("data/sample.csv").read_text()
key = "x" * 40


class Tests(unittest.TestCase):
    def test_boundaries(self):
        df = score(sample).set_index("transaction_id")
        self.assertEqual(df.loc["T002", "risk_pct"], 50)
        self.assertEqual(df.loc["T005", "risk_pct"], 0)
        self.assertEqual(df.loc["T006", "risk_pct"], 50)
        self.assertEqual(df.loc["T008", "risk_pct"], 0)

    def test_both(self):
        self.assertEqual(
            score(sample).risk_pct.tolist(), [0, 50, 0, 100, 0, 50, 0, 0, 50, 0, 0, 50]
        )

    def test_order(self):
        rows = sample.splitlines()
        self.assertEqual(
            score("\n".join(rows[:1] + rows[:0:-1])).transaction_id.tolist(),
            score(sample).transaction_id.tolist(),
        )

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            score(sample.replace("T002", "T001"))

    def test_bad_data(self):
        for bad in ["-2", "0", "1.555", "nan", ""]:
            with self.assertRaises(ValueError):
                score(sample.replace("1299", bad))
        with self.assertRaises(ValueError):
            score(sample.replace("+05:30", ""))

    def test_account_isolation(self):
        self.assertEqual(
            score(sample.replace("T004,A01", "T004,A99")).iloc[3].risk_pct, 50
        )

    @patch.dict("os.environ", FRAUD_SECRET=key)
    def test_api(self):
        with TestClient(app) as c:

            def post(seconds, text=sample):
                token = jwt.encode(
                    {
                        "sub": "batch-review",
                        "exp": int(time.time()) + seconds,
                        "aud": "fraud-api",
                    },
                    key,
                    algorithm="HS256",
                )
                return c.post(
                    "/batch",
                    headers={"Authorization": "Bearer " + token},
                    json={"csv_text": text},
                )

            self.assertEqual(post(-60).status_code, 401)
            self.assertEqual(post(60, "wrong").status_code, 422)
            self.assertEqual(post(60).json()["review"], 5)
            self.assertEqual(post(60).json()["review"], 5)
