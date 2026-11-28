# model.py
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import shap

_TRAIN_DATA = {
    "User": ["alice"]*4 + ["bob"]*3 + ["carol"]*3 + ["dave"]*4 + ["erin"]*2,
    "Failed_Attempts":     [0,1,0,2,   1,0,1,   0,1,0,   15,20,18,3,   0,1],
    "Login_Hour":          [9,10,11,14, 10,11,9, 9,10,11, 2,3,2,10,    10,11],
    "Data_Transferred_MB": [20,25,18,22, 24,19,21, 20,23,18, 950,1200,880,25, 22,24],
}

MODEL_FEATURES = [
    "anomaly_rate", "max_failed", "mean_failed",
    "max_data_mb", "off_hours_logins", "fail_burst", "exfil_signal",
]


def _build_training_frame() -> pd.DataFrame:
    df = pd.DataFrame(_TRAIN_DATA)
    feats = ["Failed_Attempts", "Login_Hour", "Data_Transferred_MB"]
    X_scaled = StandardScaler().fit_transform(df[feats])
    iso = IsolationForest(contamination=0.2, random_state=42)
    iso.fit(X_scaled)
    df["Anomaly_Result"] = iso.predict(X_scaled)

    agg = df.groupby("User").agg(
        total_logins     = ("Anomaly_Result", "size"),
        anomaly_count    = ("Anomaly_Result", lambda s: (s == -1).sum()),
        anomaly_rate     = ("Anomaly_Result", lambda s: (s == -1).mean()),
        max_failed       = ("Failed_Attempts", "max"),
        mean_failed      = ("Failed_Attempts", "mean"),
        max_data_mb      = ("Data_Transferred_MB", "max"),
        total_data_mb    = ("Data_Transferred_MB", "sum"),
        min_hour         = ("Login_Hour", "min"),
        off_hours_logins = ("Login_Hour", lambda s: (s < 6).sum()),
    ).reset_index()

    agg["fail_burst"]   = (agg["max_failed"]  >= 10).astype(int)
    agg["exfil_signal"] = (agg["max_data_mb"] >= 500).astype(int)
    agg["label"]        = (agg["User"] == "dave").astype(int)
    return agg


def _train():
    agg = _build_training_frame()
    X = agg[MODEL_FEATURES]
    y = agg["label"]
    clf = LogisticRegression(max_iter=1000, random_state=42)
    clf.fit(X, y)
    masker = shap.maskers.Independent(X)
    explainer = shap.LinearExplainer(clf, masker=masker)
    return clf, explainer


_CLF, _EXPLAINER = _train()


def _to_feature_row(payload: dict) -> pd.DataFrame:
    return pd.DataFrame([{f: payload[f] for f in MODEL_FEATURES}])


def _explain(clf, explainer, row: pd.DataFrame):
    prob = float(clf.predict_proba(row)[0, 1])
    sv = explainer.shap_values(row)
    sv = np.array(sv.values if hasattr(sv, "values") else sv)[0]
    pairs = sorted(zip(MODEL_FEATURES, sv.tolist()), key=lambda t: abs(t[1]), reverse=True)
    top = [{"feature": f, "shap": round(float(v), 4)} for f, v in pairs[:3]]
    return prob, top


def score_one(payload: dict) -> dict:
    row = _to_feature_row(payload)
    prob, top = _explain(_CLF, _EXPLAINER, row)
    return {"risk_prob": round(prob, 4), "top_contributors": top}


def score_batch(users: list[dict]) -> list[dict]:
    results = []
    for u in users:
        user_id = u.pop("user") if "user" in u else None
        scored = score_one(u)
        scored["user"] = user_id
        results.append(scored)
    return sorted(results, key=lambda r: r["risk_prob"], reverse=True)
