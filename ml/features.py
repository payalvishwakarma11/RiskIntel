
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def extract_features():

    with open(ROOT / "reports/change_report.json") as f:
        changes = json.load(f)

    with open(ROOT / "reports/impact_report.json") as f:
        impact = json.load(f)

    changed_files = changes["changed_files"]

    features = {
        "changed_files": changes["total_changed_files"],
        "lines_added": changes["total_lines_added"],
        "lines_deleted": changes["total_lines_deleted"],
        "affected_modules": impact["total_affected_modules"],
        "test_changes": sum(
            1 for name in changed_files if "test" in name.lower()
        ),
        "critical_changes": sum(
            1 for name in changed_files
            if any(word in name.lower()
                   for word in ["payment", "auth", "database"])
        )
    }

    return features


if __name__ == "__main__":
    print(extract_features())
