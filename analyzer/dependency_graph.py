
import ast
import json
from pathlib import Path
from collections import deque, defaultdict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_PATH = PROJECT_ROOT / "sample_repository"
REPORT_PATH = PROJECT_ROOT / "reports" / "change_report.json"


def get_module_name(file_path):
    return ".".join(file_path.relative_to(REPO_PATH).with_suffix("").parts)


def analyze_dependencies():

    dependency_graph = defaultdict(set)

    # Scan all Python files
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

    # Build reverse dependency graph
    reverse_graph = defaultdict(set)

    for module, dependencies in dependency_graph.items():
        for dependency in dependencies:
            reverse_graph[dependency].add(module)

    # Read changed files from previous analyzer
    with open(REPORT_PATH, encoding="utf-8") as file:
        change_report = json.load(file)

    changed_modules = [
        get_module_name(REPO_PATH / filename)
        for filename in change_report["changed_files"]
        if filename.endswith(".py")
    ]

    # Find directly and indirectly affected modules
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
            module: sorted(list(dependencies))
            for module, dependencies in dependency_graph.items()
        }
    }

    print("\nDEPENDENCY IMPACT ANALYSIS")
    print("=" * 40)

    print("\nChanged modules:")
    for module in changed_modules:
        print(" -", module)

    print("\nPotentially affected modules:")
    for module in sorted(affected):
        print(" -", module)

    print("\nTotal affected modules:", len(affected))

    output_path = PROJECT_ROOT / "reports" / "impact_report.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=4)

    print("\nImpact report saved:", output_path)

    return result


if __name__ == "__main__":
    analyze_dependencies()
