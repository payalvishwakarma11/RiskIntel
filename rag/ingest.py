import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "rag" / "knowledge_base.txt"
OUTPUT = ROOT / "data" / "knowledge_index.json"

# Keep repository ingestion bounded and avoid generated, binary and dependency files.
IGNORED_DIRS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".next", "dist", "build",
    "coverage", "vendor", "target"
}
TEXT_SUFFIXES = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    ".java", ".kt", ".go", ".rs", ".cs", ".cpp", ".c", ".h",
    ".html", ".css", ".scss", ".json", ".toml", ".yaml", ".yml",
    ".md", ".txt", ".sql", ".sh", ".xml"
}
IMPORTANT_NAMES = {
    "readme", "pyproject.toml", "requirements.txt", "package.json",
    "pom.xml", "build.gradle", "build.gradle.kts", "go.mod",
    "cargo.toml", "dockerfile", "makefile"
}
MAX_FILES = 60
MAX_FILE_CHARS = 5000
MAX_TOTAL_CHARS = 180000


def _is_ignored(path):
    return any(part.lower() in IGNORED_DIRS for part in path.parts)


def _repository_documents(repo_root):
    if not repo_root or not repo_root.exists():
        return []

    candidates = []
    for path in repo_root.rglob("*"):
        if not path.is_file() or _is_ignored(path.relative_to(repo_root)):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name.lower() not in IMPORTANT_NAMES:
            continue
        try:
            if path.stat().st_size > MAX_FILE_CHARS * 2:
                continue
        except OSError:
            continue
        candidates.append(path)

    # Prefer project documentation and manifests, then source files.
    candidates.sort(key=lambda p: (
        0 if p.name.lower().startswith("readme") or p.name.lower() in IMPORTANT_NAMES else 1,
        len(p.parts),
        str(p).lower()
    ))

    documents = []
    total_chars = 0
    for path in candidates[:MAX_FILES]:
        try:
            content = path.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            continue
        if not content:
            continue
        content = content[:MAX_FILE_CHARS]
        if total_chars + len(content) > MAX_TOTAL_CHARS:
            break
        relative = path.relative_to(repo_root).as_posix()
        documents.append({
            "id": f"repo:{relative}",
            "source": "repository",
            "path": relative,
            "content": f"Repository file: {relative}\n{content}"
        })
        total_chars += len(content)

    return documents


def ingest_documents():
    text = SOURCE.read_text(encoding="utf-8")
    documents = []
    for index, part in enumerate(text.split("DOCUMENT"), start=1):
        content = part.strip()
        if content:
            documents.append({
                "id": f"general:{index}",
                "source": "general",
                "content": content
            })

    repo_root_value = os.environ.get("TARGET_REPO")
    repo_documents = _repository_documents(
        Path(repo_root_value) if repo_root_value else None
    )
    documents.extend(repo_documents)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as file:
        json.dump(documents, file, indent=2, ensure_ascii=False)

    print("Knowledge base indexed successfully!")
    print("General documents:", len(documents) - len(repo_documents))
    print("Repository documents:", len(repo_documents))
    print("Saved:", OUTPUT)


if __name__ == "__main__":
    ingest_documents()
