
from joblib import load
from pathlib import Path

from ml.features import extract_features

ROOT = Path(__file__).resolve().parent.parent

model = load(ROOT / "ml" / "risk_model.joblib")


def predict_risk():

    features = extract_features()

    feature_order = [
        "changed_files",
        "lines_added",
        "lines_deleted",
        "affected_modules",
        "test_changes",
        "critical_changes"
    ]

    values = [[features[key] for key in feature_order]]

    prediction = model.predict(values)[0]

    probabilities = model.predict_proba(values)[0]

    confidence = max(probabilities) * 100

    result = {
        "risk_level": prediction,
        "model_confidence": round(float(confidence), 2),
        "features": features
    }

    print("\nML RISK PREDICTION")
    print("==========================")
    print("Risk level:", prediction)
    print("Model confidence:", round(float(confidence), 2), "%")
    print("Features:", features)

    return result


if __name__ == "__main__":
    predict_risk()
