
import subprocess
import json
from pathlib import Path


# Locate the sample Git repository
PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_PATH = PROJECT_ROOT / "sample_repository"


def run_git_command(command):

    result = subprocess.run(
        command,
        cwd=REPO_PATH,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())

    return result.stdout


def analyze_code_changes():

    print("\nAI CHANGE-RISK INTELLIGENCE AGENT")
    print("=" * 45)

    # Get changed files
    changed_files = run_git_command([
        "git", "diff", "--name-only",
        "HEAD~1", "HEAD"
    ]).splitlines()

    # Get addition and deletion statistics
    statistics = run_git_command([
        "git", "diff", "--numstat",
        "HEAD~1", "HEAD"
    ])

    # Get actual code differences
    diff_output = run_git_command([
        "git", "diff", "--unified=0",
        "HEAD~1", "HEAD"
    ])

    file_statistics = []

    for line in statistics.splitlines():

        parts = line.split("\t")

        if len(parts) == 3:
            added, deleted, filename = parts

            file_statistics.append({
                "file": filename,
                "lines_added": added,
                "lines_deleted": deleted
            })

    added_lines = []
    deleted_lines = []

    for line in diff_output.splitlines():

        if line.startswith("+++") or line.startswith("---"):
            continue

        if line.startswith("+"):
            added_lines.append(line[1:])

        elif line.startswith("-"):
            deleted_lines.append(line[1:])

    # Generate analysis report
    report = {
        "repository": str(REPO_PATH.name),
        "changed_files": changed_files,
        "total_changed_files": len(changed_files),
        "file_statistics": file_statistics,
        "total_lines_added": len(added_lines),
        "total_lines_deleted": len(deleted_lines),
        "added_code": added_lines,
        "deleted_code": deleted_lines
    }

    print("\nCHANGED FILES:")

    for filename in changed_files:
        print(" -", filename)

    print("\nCHANGE STATISTICS:")

    print("Files changed:", len(changed_files))
    print("Lines added:", len(added_lines))
    print("Lines deleted:", len(deleted_lines))

    print("\nADDED CODE:")

    for line in added_lines:
        print("+", line)

    print("\nDELETED CODE:")

    for line in deleted_lines:
        print("-", line)

    # Save report as JSON
    report_path = PROJECT_ROOT / "reports" / "change_report.json"

    report_path.parent.mkdir(exist_ok=True)

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nREPORT SAVED:")
    print(report_path)

    return report


if __name__ == "__main__":
    analyze_code_changes()
