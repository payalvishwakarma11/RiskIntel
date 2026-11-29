
import json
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


# Node 1: Read code changes
def analyze_changes(state: AgentState):

    with open(ROOT / "reports/change_report.json") as file:
        changes = json.load(file)

    return {"changes": changes}


# Node 2: Read dependency impact
def analyze_impact(state: AgentState):

    with open(ROOT / "reports/impact_report.json") as file:
        impact = json.load(file)

    return {"impact": impact}


# Node 3: ML risk prediction
def predict_risk(state: AgentState):

    changes = state["changes"]
    impact = state["impact"]

    features = {
        "changed_files": changes["total_changed_files"],
        "lines_added": changes["total_lines_added"],
        "lines_deleted": changes["total_lines_deleted"],
        "affected_modules": impact["total_affected_modules"],
        "test_changes": sum(
            1 for f in changes["changed_files"]
            if "test" in f.lower()
        ),
        "critical_changes": sum(
            1 for f in changes["changed_files"]
            if any(word in f.lower()
                   for word in ["payment", "auth", "database"])
        )
    }

    model = load(ROOT / "ml" / "risk_model.joblib")

    columns = [
        "changed_files",
        "lines_added",
        "lines_deleted",
        "affected_modules",
        "test_changes",
        "critical_changes"
    ]

    prediction = model.predict(
        [[features[column] for column in columns]]
    )[0]

    return {
        "risk": {
            "risk_level": str(prediction),
            "features": features
        }
    }


# Node 4: Retrieve relevant documentation
def retrieve_evidence(state: AgentState):

    changed = ", ".join(
        state["changes"]["changed_files"]
    )

    affected = ", ".join(
        state["impact"]["affected_modules"]
    )

    query = (
        f"Changed files: {changed}. "
        f"Affected modules: {affected}. "
        "Find relevant incidents, interface contracts "
        "and regression testing recommendations."
    )

    evidence = retrieve_documents(query, top_k=3)

    return {"evidence": evidence}


# Node 5: Recommend tests and generate report
def generate_report(state: AgentState):

    changes = state["changes"]
    impact = state["impact"]
    risk = state["risk"]

    recommendations = []

    for filename in changes["changed_files"]:

        if "payment" in filename.lower():
            recommendations.append(
                "Run payment and checkout integration tests."
            )

        if "inventory" in filename.lower():
            recommendations.append(
                "Run inventory stock validation tests."
            )

        if "checkout" in filename.lower():
            recommendations.append(
                "Run complete order placement regression tests."
            )

    if not recommendations:
        recommendations.append(
            "Run relevant unit and regression tests."
        )

    recommendations.append(
        "Review the changes before deployment."
    )

    report = {
        "changed_files": changes["changed_files"],
        "affected_modules": impact["affected_modules"],
        "risk_level": risk["risk_level"],
        "risk_features": risk["features"],
        "recommended_tests": recommendations,
        "supporting_evidence": state["evidence"],
        "deployment_decision": "Manual review required"
    }

    output = ROOT / "reports" / "ai_risk_report.json"

    with open(output, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nAI AGENT ANALYSIS")
    print("============================")
    print(json.dumps(report, indent=4))

    print("\nFinal report saved:", output)

    return {
        "recommendations": recommendations,
        "final_report": report
    }


# Create LangGraph workflow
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

    result = agent.invoke({})

    print("\nAI AGENT COMPLETED SUCCESSFULLY!")
