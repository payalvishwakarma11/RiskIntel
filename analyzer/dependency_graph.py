
import os
import ast
import json
from pathlib import Path
from collections import deque, defaultdict

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REPO_PATH = Path(
    os.environ.get("TARGET_REPO", PROJECT_ROOT / "sample_repository")
)

REPORTS_PATH = PROJECT_ROOT / "reports"
REPORT_PATH = REPORTS_PATH / "change_report.json"


def get_module_name(file_path):
    return ".".join(
        file_path.relative_to(REPO_PATH).with_suffix("").parts
    )


def analyze_dependencies():
    if not REPO_PATH.exists():
        raise FileNotFoundError(f"Repository not found: {REPO_PATH}")

    dependency_graph = defaultdict(set)

    for file_path in REPO_PATH.rglob("*.py"):
        if "__pycache__" in file_path.parts:
            continue

        module = get_module_name(file_path)

        try:
            source = file_path.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (SyntaxError, UnicodeDecodeError):
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    dependency_graph[module].add(alias.name)

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    dependency_graph[module].add(node.module)

    reverse_graph = defaultdict(set)

    for module, dependencies in dependency_graph.items():
        for dependency in dependencies:
            reverse_graph[dependency].add(module)

    if not REPORT_PATH.exists():
        raise FileNotFoundError("Change report not found.")

    with open(REPORT_PATH, encoding="utf-8") as file:
        change_report = json.load(file)

    changed_modules = [
        get_module_name(REPO_PATH / filename)
        for filename in change_report["changed_files"]
        if filename.endswith(".py")
        and (REPO_PATH / filename).exists()
    ]

    affected = set()
    queue = deque(changed_modules)

    while queue:
        current = queue.popleft()

        for dependent in reverse_graph[current]:
            if dependent not in affected and dependent not in changed_modules:
                affected.add(dependent)
                queue.append(dependent)

    result = {
        "changed_modules": changed_modules,
        "affected_modules": sorted(affected),
        "total_affected_modules": len(affected),
        "dependencies": {
            module: sorted(dependencies)
            for module, dependencies in dependency_graph.items()
        }
    }

    REPORTS_PATH.mkdir(parents=True, exist_ok=True)

    output_path = REPORTS_PATH / "impact_report.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=4)

    print("Dependency impact analysis completed.")
    print("Repository:", REPO_PATH)
    print("Affected modules:", len(affected))
    print("Report saved:", output_path)

    return result


if __name__ == "__main__":
    analyze_dependencies()
