import json
import os
from pathlib import Path
from typing import TypedDict

from joblib import load
from langgraph.graph import StateGraph, START, END
from rag.retrieval import retrieve_documents

ROOT = Path(__file__).resolve().parent.parent


class AgentState(TypedDict, total=False):
    changes: dict
    impact: dict
    risk: dict
    evidence: list
    recommendations: list
    final_report: dict


def analyze_changes(state: AgentState):
    with open(ROOT / "reports/change_report.json", encoding="utf-8") as file:
        return {"changes": json.load(file)}


def analyze_impact(state: AgentState):
    with open(ROOT / "reports/impact_report.json", encoding="utf-8") as file:
        return {"impact": json.load(file)}


def predict_risk(state: AgentState):
    changes = state["changes"]
    impact = state["impact"]
    features = {
        "changed_files": changes["total_changed_files"],
        "lines_added": changes["total_lines_added"],
        "lines_deleted": changes["total_lines_deleted"],
        "affected_modules": impact["total_affected_modules"],
        "test_changes": sum(1 for f in changes["changed_files"] if "test" in f.lower()),
        "critical_changes": sum(
            1 for f in changes["changed_files"]
            if any(word in f.lower() for word in [
                "payment", "auth", "database", "security", "config",
                "migration", "permission", "token", "credential"
            ])
        )
    }
    model = load(ROOT / "ml" / "risk_model.joblib")
    columns = ["changed_files", "lines_added", "lines_deleted",
               "affected_modules", "test_changes", "critical_changes"]
    prediction = model.predict([[features[column] for column in columns]])[0]
    return {"risk": {"risk_level": str(prediction), "features": features}}


def retrieve_evidence(state: AgentState):
    changed = ", ".join(state["changes"].get("changed_files", []))
    affected = ", ".join(state["impact"].get("affected_modules", []))
    changed_code = " ".join(
        state["changes"].get("added_code", []) +
        state["changes"].get("deleted_code", [])
    )
    # Use the actual diff as retrieval context so results follow the repository
    # being analyzed instead of matching a fixed domain such as payments.
    query = (
        f"Changed repository files: {changed}. "
        f"Potentially affected modules: {affected}. "
        f"Code change context: {changed_code[:6000]}. "
        "Find project-specific documentation, related implementation details, "
        "interface contracts, failure modes and relevant regression tests."
    )
    return {"evidence": retrieve_documents(query, top_k=3)}


def build_risk_explanation(changes, impact, risk, evidence):
    features = risk["features"]
    changed_files = changes.get("changed_files", [])
    affected_modules = impact.get("affected_modules", [])
    direct = impact.get("directly_affected_modules", [])
    parts = [
        f"The ML model classified this change as {risk['risk_level']} risk.",
        f"{len(changed_files)} file(s) changed ({features['lines_added']} additions, "
        f"{features['lines_deleted']} deletions)."
    ]
    if affected_modules:
        parts.append(
            f"Static dependency analysis found {len(direct)} direct and "
            f"{len(affected_modules)} total potentially affected module(s): "
            + ", ".join(affected_modules[:8]) + "."
        )
    else:
        parts.append(
            "No local dependent modules were resolved from detected imports. "
            "The changed code may be isolated or use dynamic/runtime dependencies "
            "that static analysis cannot resolve."
        )
    if features["critical_changes"]:
        parts.append(
            f"{features['critical_changes']} change(s) touch security-, authentication-, "
            "database-, payment- or configuration-sensitive paths."
        )
    if features["test_changes"]:
        parts.append(f"{features['test_changes']} test-related file(s) changed.")
    else:
        parts.append("No test files changed in this commit range.")
    parts.append(
        f"RAG retrieval returned {len(evidence)} supporting document item(s)."
        if evidence else "No matching supporting documentation was retrieved."
    )
    parts.append(
        "Risk is a model prediction and impact is static dependency inference; "
        "neither guarantees a defect or complete runtime impact detection."
    )
    return " ".join(parts)


def _recommend_tests(changes, impact, repo_root):
    changed_files = changes.get("changed_files", [])
    changed_text = " ".join(changed_files).lower()
    changed_code = " ".join(changes.get("added_code", []) + changes.get("deleted_code", [])).lower()
    affected = impact.get("affected_modules", [])
    tests = []

    ignored = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist"}
    test_files = []
    for path in repo_root.rglob("*"):
        if not path.is_file() or any(part in ignored for part in path.parts):
            continue
        name = path.name.lower()
        if (name.startswith("test_") or name.endswith(
            ("_test.py", ".spec.js", ".spec.ts", ".test.js", ".test.ts", ".test.tsx")
        ) or "tests" in {part.lower() for part in path.parts}):
            test_files.append(path.relative_to(repo_root).as_posix())

    tokens = {
        Path(item).stem.lower().replace("test_", "").replace("_test", "")
        for item in changed_files + affected
    }
    related = [test for test in test_files if any(token and token in test.lower() for token in tokens)]
    if related:
        tests.append("Run related existing test files: " + ", ".join(related[:8]) + ".")

    manifests = {p.name.lower() for p in repo_root.iterdir()} if repo_root.exists() else set()
    if manifests & {"pytest.ini", "pyproject.toml", "setup.cfg"}:
        tests.append("Run the Python test suite with: pytest -q.")
    if "package.json" in manifests:
        tests.append("Run the JavaScript/TypeScript test script configured in package.json.")
    if "pom.xml" in manifests:
        tests.append("Run the Java/Maven test suite with: mvn test.")
    if manifests & {"build.gradle", "build.gradle.kts"}:
        tests.append("Run the Gradle test suite with: ./gradlew test.")
    if "go.mod" in manifests:
        tests.append("Run Go tests with: go test ./....")

    combined = changed_text + " " + changed_code
    rules = [
        (("angle", "geometry", "coordinate", "landmark", "pose", "motion"),
         "Test numeric boundaries, invalid or zero-length inputs, expected angle/coordinate ranges and representative posture or motion cases."),
        (("class", "classify", "classifier", "model", "predict", "label"),
         "Test each affected classification/prediction class, boundary conditions, unknown inputs and expected output labels."),
        (("api", "route", "endpoint", "request", "response"),
         "Test successful API responses, invalid payloads, error handling and response-schema compatibility."),
        (("database", "query", "schema", "migration"),
         "Test database reads/writes, schema compatibility, transaction rollback and migration behavior."),
        (("auth", "login", "token", "permission", "credential", "security"),
         "Test valid and invalid credentials, authorization boundaries, expired tokens and unauthorized access."),
        (("payment", "checkout", "order", "invoice", "price"),
         "Test valid, zero, negative and boundary amounts, failure handling and end-to-end transaction flows."),
        (("ui", "component", "frontend", "css", "html"),
         "Run component/UI regression checks for rendering, interactions and responsive layouts.")
    ]
    for keywords, recommendation in rules:
        if any(word in combined for word in keywords):
            tests.append(recommendation)

    if affected:
        tests.append("Prioritize regression tests for affected modules: " + ", ".join(affected[:8]) + ".")
    elif changed_files:
        tests.append("No dependent module was statically resolved; inspect callers and run the changed module's unit tests.")
    if not tests:
        tests.append("Inspect changed functions and run the repository's configured test suite; no matching test runner or test files were detected.")
    tests.append("Review impact evidence and validate results before deployment.")
    return list(dict.fromkeys(tests))


def generate_report(state: AgentState):
    changes = state["changes"]
    impact = state["impact"]
    risk = state["risk"]
    evidence = state.get("evidence", [])
    repo_root = Path(os.environ.get("TARGET_REPO", ROOT / "sample_repository"))
    recommendations = _recommend_tests(changes, impact, repo_root)
    risk_explanation = build_risk_explanation(changes, impact, risk, evidence)
    report = {
        "changed_files": changes.get("changed_files", []),
        "affected_modules": impact.get("affected_modules", []),
        "directly_affected_modules": impact.get("directly_affected_modules", []),
        "impact_evidence": impact.get("impact_evidence", []),
        "impact_analysis_note": impact.get("analysis_note", ""),
        "risk_level": risk["risk_level"],
        "risk_features": risk["features"],
        "risk_explanation": risk_explanation,
        "recommended_tests": recommendations,
        "supporting_evidence": evidence,
        "deployment_decision": "Manual review required"
    }
    output = ROOT / "reports" / "ai_risk_report.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)
    print("\nAI AGENT ANALYSIS")
    print("============================")
    print(json.dumps(report, indent=4))
    print("\nFinal report saved:", output)
    return {"recommendations": recommendations, "final_report": report}


graph = StateGraph(AgentState)
graph.add_node("changes", analyze_changes)
graph.add_node("impact", analyze_impact)
graph.add_node("risk", predict_risk)
graph.add_node("evidence", retrieve_evidence)
graph.add_node("report", generate_report)
graph.add_edge(START, "changes")
graph.add_edge("changes", "impact")
graph.add_edge("impact", "risk")
graph.add_edge("risk", "evidence")
graph.add_edge("evidence", "report")
graph.add_edge("report", END)
agent = graph.compile()


if __name__ == "__main__":
    agent.invoke({})
    print("\nAI AGENT COMPLETED SUCCESSFULLY!")
