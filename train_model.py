"""Melatih model churn dari dataset Telco (pipeline sama dengan notebook Part 2).

Pemakaian:
    python train_model.py          # latih Random Forest dengan parameter hasil tuning di Colab
    python train_model.py --tune   # ulangi RandomizedSearchCV (lebih lama, ~1-2 menit)
Keluaran: model/churn_model.pkl dan model/metrics.json
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE = Path(__file__).resolve().parent
DATA_PATH = BASE / "data" / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
MODEL_PATH = BASE / "model" / "churn_model.pkl"
METRICS_PATH = BASE / "model" / "metrics.json"

RANDOM_STATE = 42
NUM_COLS = ["tenure", "MonthlyCharges", "TotalCharges"]
SERVICE_COLS = ["MultipleLines", "OnlineSecurity", "OnlineBackup", "DeviceProtection",
                "TechSupport", "StreamingTV", "StreamingMovies"]
# Parameter terbaik hasil RandomizedSearchCV di notebook Part 2 (Random Forest, scoring F1)
BEST_PARAMS = dict(n_estimators=200, min_samples_leaf=20, max_depth=None, class_weight="balanced")


def load_clean(path=DATA_PATH):
    """Preprocessing yang sama dengan notebook: perbaiki TotalCharges, samakan kategori, target 0/1."""
    data = pd.read_csv(path).drop_duplicates().dropna(subset=["Churn"]).copy()
    data["TotalCharges"] = pd.to_numeric(data["TotalCharges"], errors="coerce").fillna(0)
    for c in SERVICE_COLS:
        data[c] = data[c].replace({"No internet service": "No", "No phone service": "No"})
    data["Churn"] = data["Churn"].map({"Yes": 1, "No": 0})
    data = data.dropna(subset=["Churn"]).copy()
    data["Churn"] = data["Churn"].astype(int)
    for c in NUM_COLS:
        data.loc[data[c] < 0, c] = np.nan
    return data


def make_prep(cat_cols):
    return ColumnTransformer([
        ("numerik", Pipeline([("imputer", SimpleImputer(strategy="median")),
                              ("scaler", StandardScaler())]), NUM_COLS),
        ("kategorikal", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                                  ("encoder", OneHotEncoder(drop="if_binary", handle_unknown="ignore",
                                                            sparse_output=False))]), cat_cols),
    ])


def _metrics(model, X, y):
    pred, prob = model.predict(X), model.predict_proba(X)[:, 1]
    return {"accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred, zero_division=0),
            "recall": recall_score(y, pred, zero_division=0), "f1": f1_score(y, pred, zero_division=0),
            "roc_auc": roc_auc_score(y, prob)}


def train_and_save(tune=False):
    data = load_clean()
    X = data.drop(columns=["customerID", "Churn"])
    y = data["Churn"]
    cat_cols = [c for c in X.columns if c not in NUM_COLS]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE)

    pipe = Pipeline([("prep", make_prep(cat_cols)),
                     ("clf", RandomForestClassifier(random_state=RANDOM_STATE))])
    if tune:
        grid = {"clf__n_estimators": [100, 200, 300], "clf__max_depth": [5, 8, 12, None],
                "clf__min_samples_leaf": [1, 5, 10, 20], "clf__class_weight": [None, "balanced"]}
        search = RandomizedSearchCV(pipe, grid, n_iter=20, scoring="f1", n_jobs=-1,
                                    cv=StratifiedKFold(5, shuffle=True, random_state=RANDOM_STATE),
                                    random_state=RANDOM_STATE)
        search.fit(X_train, y_train)
        model = search.best_estimator_
        params = {k.replace("clf__", ""): v for k, v in search.best_params_.items()}
    else:
        pipe.set_params(**{f"clf__{k}": v for k, v in BEST_PARAMS.items()})
        model = pipe.fit(X_train, y_train)
        params = BEST_PARAMS

    names = [n.split("__", 1)[1] for n in model.named_steps["prep"].get_feature_names_out()]
    imp = pd.Series(model.named_steps["clf"].feature_importances_, index=names).sort_values(ascending=False)
    info = {
        "model_name": "Random Forest (tuned)",
        "params": params,
        "n_train": int(len(X_train)), "n_test": int(len(X_test)),
        "test": {k: round(float(v), 4) for k, v in _metrics(model, X_test, y_test).items()},
        "train": {k: round(float(v), 4) for k, v in _metrics(model, X_train, y_train).items()},
        "top_features": [{"name": k, "importance": round(float(v), 4)} for k, v in imp.head(8).items()],
    }
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return model, info


if __name__ == "__main__":
    _, info = train_and_save(tune="--tune" in sys.argv)
    print("Model disimpan di", MODEL_PATH)
    print(json.dumps(info["test"], indent=2))
