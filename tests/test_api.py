"""Uji sederhana API:  python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app  # noqa: E402

HIGH = {"gender": "Female", "SeniorCitizen": 0, "Partner": "No", "Dependents": "No", "PhoneService": "Yes",
        "MultipleLines": "No", "InternetService": "Fiber optic", "OnlineSecurity": "No", "OnlineBackup": "No",
        "DeviceProtection": "No", "TechSupport": "No", "StreamingTV": "Yes", "StreamingMovies": "Yes",
        "tenure": 3, "Contract": "Month-to-month", "PaperlessBilling": "Yes",
        "PaymentMethod": "Electronic check", "MonthlyCharges": 89.5}
LOW = dict(HIGH, gender="Male", Partner="Yes", Dependents="Yes", MultipleLines="Yes", InternetService="DSL",
           OnlineSecurity="Yes", OnlineBackup="Yes", DeviceProtection="Yes", TechSupport="Yes",
           StreamingTV="No", StreamingMovies="No", tenure=60, Contract="Two year", PaperlessBilling="No",
           PaymentMethod="Bank transfer (automatic)", MonthlyCharges=65.2)


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_index_and_schema(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        fields = self.client.get("/api/schema").get_json()["fields"]
        self.assertEqual(len(fields), 19)

    def test_high_risk_customer(self):
        r = self.client.post("/api/predict", json=HIGH).get_json()
        self.assertEqual(r["prediction"], 1)
        self.assertGreater(r["probability"], 0.5)

    def test_low_risk_customer(self):
        r = self.client.post("/api/predict", json=LOW).get_json()
        self.assertEqual(r["prediction"], 0)
        self.assertLess(r["probability"], 0.5)

    def test_no_internet_forces_services_to_no(self):
        r = self.client.post("/api/predict", json=dict(HIGH, InternetService="No", TechSupport="Yes")).get_json()
        self.assertEqual(r["input"]["TechSupport"], "No")

    def test_invalid_input(self):
        self.assertEqual(self.client.post("/api/predict", json=dict(HIGH, Contract="Weekly")).status_code, 400)
        bad = dict(HIGH); bad.pop("tenure")
        self.assertEqual(self.client.post("/api/predict", json=bad).status_code, 400)
        self.assertEqual(self.client.post("/api/predict", data="bukan json").status_code, 400)


if __name__ == "__main__":
    unittest.main()
