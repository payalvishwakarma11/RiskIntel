import ast
import json
import os
import re
from collections import defaultdict, deque
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_PATH = Path(os.environ.get("TARGET_REPO", PROJECT_ROOT / "sample_repository"))
REPORTS_PATH = PROJECT_ROOT / "reports"
REPORT_PATH = REPORTS_PATH / "change_report.json"

CODE_EXTENSIONS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".go"}
IGNORED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "site-packages", "dist", "build", ".next"}


def _module_name(path):
    return path.relative_to(REPO_PATH).as_posix().rsplit(".", 1)[0]


def _python_imports(path, source):
    imports = set()
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return imports
    current = path.relative_to(REPO_PATH).with_suffix("")
    package_parts = list(current.parts[:-1])
    if (path.parent / "__init__.py").exists():
        package_parts.append(current.name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package_parts[:max(0, len(package_parts) - node.level + 1)]
                if node.module:
                    base.extend(node.module.split("."))
                if base:
                    imports.add(".".join(base))
            elif node.module:
                imports.add(node.module)
    return imports


def _text_imports(path, source):
    imports = set()
    suffix = path.suffix.lower()
    if suffix in {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}:
        patterns = [
            r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]""",
            r"""require\(\s*['"]([^'"]+)['"]\s*\)""",
            r"""import\(\s*['"]([^'"]+)['"]\s*\)"""
        ]
        for pattern in patterns:
            imports.update(re.findall(pattern, source))
    elif suffix in {".java", ".kt"}:
        imports.update(re.findall(r"^\s*import\s+(?:static\s+)?([\w.]+)", source, re.M))
    elif suffix == ".go":
        block = re.search(r'import\s*\((.*?)\)', source, re.S)
        if block:
            imports.update(re.findall(r'"([^"]+)"', block.group(1)))
        imports.update(re.findall(r'^\s*import\s+"([^"]+)"', source, re.M))
    return imports


def _resolve_import(import_name, source_path, module_index, basename_index):
    cleaned = import_name.strip().replace("\\", "/").strip("'\"")
    if not cleaned:
        return None
    if cleaned.startswith("."):
        relative_source = (
            source_path.relative_to(REPO_PATH)
            if source_path.is_absolute()
            else source_path
        )
        candidate = (relative_source.parent / cleaned).as_posix().removeprefix("./")
        candidates = [candidate]
        candidates.extend(candidate + ext for ext in (".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".go"))
        candidates.extend(candidate + "/index" + ext for ext in (".js", ".jsx", ".ts", ".tsx"))
        for item in candidates:
            key = item.rsplit(".", 1)[0]
            if key in module_index:
                return module_index[key]
    dotted = cleaned.replace("/", ".")
    dotted = re.sub(r"\.(py|js|jsx|ts|tsx|mjs|cjs|java|kt|go)$", "", dotted)
    parts = [part for part in dotted.split(".") if part]
    for end in range(len(parts), 0, -1):
        candidate = "/".join(parts[:end])
        if candidate in module_index:
            return module_index[candidate]
    if parts:
        matches = basename_index.get(parts[-1], [])
        if len(matches) == 1:
            return matches[0]
    return None


def analyze_dependencies():
    if not REPO_PATH.exists():
        raise FileNotFoundError(f"Repository not found: {REPO_PATH}")
    if not REPORT_PATH.exists():
        raise FileNotFoundError("Change report not found.")
    with REPORT_PATH.open(encoding="utf-8") as file:
        change_report = json.load(file)

    source_files = []
    for path in REPO_PATH.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in CODE_EXTENSIONS:
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        source_files.append(path)

    module_index = {}
    basename_index = defaultdict(list)
    for path in source_files:
        module = _module_name(path)
        module_index[module] = module
        basename_index[path.stem].append(module)

    dependency_graph = defaultdict(set)
    import_evidence = []
    for path in source_files:
        module = _module_name(path)
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        imports = _python_imports(path, source) if path.suffix.lower() == ".py" else _text_imports(path, source)
        for imported in imports:
            resolved = _resolve_import(imported, path, module_index, basename_index)
            if resolved and resolved != module:
                dependency_graph[module].add(resolved)
                import_evidence.append({"source": module, "depends_on": resolved, "import": imported})

    reverse_graph = defaultdict(set)
    for module, dependencies in dependency_graph.items():
        for dependency in dependencies:
            reverse_graph[dependency].add(module)

    changed_modules = []
    for filename in change_report.get("changed_files", []):
        if Path(filename).suffix.lower() in CODE_EXTENSIONS:
            changed_modules.append(Path(filename).as_posix().rsplit(".", 1)[0])
    changed_modules = sorted(set(changed_modules))

    affected = set()
    queue = deque(changed_modules)
    while queue:
        current = queue.popleft()
        for dependent in reverse_graph.get(current, set()):
            if dependent not in affected and dependent not in changed_modules:
                affected.add(dependent)
                queue.append(dependent)

    direct_affected = sorted({
        dependent for changed in changed_modules
        for dependent in reverse_graph.get(changed, set())
        if dependent not in changed_modules
    })
    evidence = [item for item in import_evidence if item["depends_on"] in changed_modules]
    result = {
        "changed_modules": changed_modules,
        "affected_modules": sorted(affected),
        "directly_affected_modules": direct_affected,
        "total_affected_modules": len(affected),
        "dependency_edges": import_evidence,
        "impact_evidence": evidence,
        "analyzed_source_files": len(source_files),
        "supported_languages": sorted({path.suffix.lower().lstrip(".") for path in source_files}),
        "analysis_note": (
            "Impact is inferred from statically detectable local imports. Dynamic imports, "
            "reflection, runtime dependency injection and external service calls may not be fully discoverable."
        )
    }
    REPORTS_PATH.mkdir(parents=True, exist_ok=True)
    output_path = REPORTS_PATH / "impact_report.json"
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=4)
    print("Dependency impact analysis completed.")
    print("Repository:", REPO_PATH)
    print("Analyzed source files:", len(source_files))
    print("Changed modules:", len(changed_modules))
    print("Affected modules:", len(affected))
    print("Report saved:", output_path)
    return result


if __name__ == "__main__":
    analyze_dependencies()
