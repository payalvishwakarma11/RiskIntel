
import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from joblib import dump

ROOT = Path(__file__).resolve().parent.parent

# Initial synthetic training dataset
data = {
    "changed_files": [1, 2, 5, 1, 8, 3, 2, 10, 1, 4,
                      6, 2, 9, 1, 3, 7, 2, 5, 1, 8],
    "lines_added": [5, 10, 200, 2, 400, 80, 20, 500, 3, 150,
                    250, 15, 350, 5, 100, 300, 30, 180, 8, 450],
    "lines_deleted": [2, 5, 100, 1, 200, 40, 10, 300, 1, 70,
                      120, 8, 200, 2, 50, 150, 15, 80, 3, 250],
    "affected_modules": [0, 1, 4, 0, 8, 3, 1, 9, 0, 5,
                         6, 1, 8, 0, 3, 7, 1, 5, 0, 9],
    "test_changes": [1, 0, 0, 1, 0, 0, 1, 0, 1, 0,
                     0, 1, 0, 1, 0, 0, 1, 0, 1, 0],
    "critical_changes": [0, 0, 1, 0, 1, 1, 0, 1, 0, 1,
                         1, 0, 1, 0, 0, 1, 0, 1, 0, 1],
    "risk": ["Low", "Low", "High", "Low", "High",
             "Medium", "Low", "High", "Low", "High",
             "High", "Low", "High", "Low", "Medium",
             "High", "Low", "High", "Low", "High"]
}

df = pd.DataFrame(data)

X = df.drop(columns=["risk"])
y = df["risk"]

model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    class_weight="balanced"
)

model.fit(X, y)

model_path = ROOT / "ml" / "risk_model.joblib"
dump(model, model_path)

print("ML model trained successfully!")
print("Model saved:", model_path)
