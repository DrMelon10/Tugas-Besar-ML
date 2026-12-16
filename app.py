"""Aplikasi web prediksi customer churn (Flask + Vue).

Menjalankan:  python app.py   ->  http://127.0.0.1:5000
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, request

import train_model
from schema import FEATURE_ORDER, FIELDS, business_notes, risk_level, validate

BASE = Path(__file__).resolve().parent
THRESHOLD = 0.5

app = Flask(__name__, static_folder="static", static_url_path="/static")


def load_model():
    """Muat model dari model/churn_model.pkl; jika gagal (mis. beda versi scikit-learn), latih ulang dari CSV."""
    try:
        return joblib.load(train_model.MODEL_PATH)
    except Exception as exc:  # noqa: BLE001
        print(f"[peringatan] Model tidak dapat dimuat ({exc}). Melatih ulang dari dataset...")
        return train_model.train_and_save()[0]


def load_info():
    try:
        return json.loads(train_model.METRICS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"model_name": "Random Forest", "params": {}, "test": {}, "top_features": []}


model = load_model()
model_info = load_info()


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/schema")
def api_schema():
    return jsonify({"fields": FIELDS})


@app.get("/api/model-info")
def api_model_info():
    return jsonify(model_info)


@app.post("/api/predict")
def api_predict():
    clean, errors = validate(request.get_json(silent=True))
    if errors:
        return jsonify({"errors": errors}), 400
    row = pd.DataFrame([clean])[FEATURE_ORDER]
    prob = float(model.predict_proba(row)[0, 1])
    churn = prob >= THRESHOLD
    return jsonify({
        "prediction": int(churn),
        "label": "Berisiko churn" if churn else "Kemungkinan bertahan",
        "probability": round(prob, 4),
        "risk_level": risk_level(prob),
        "threshold": THRESHOLD,
        "notes": business_notes(clean),
        "input": clean,
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
