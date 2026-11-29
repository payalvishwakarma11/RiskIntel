
import os
import subprocess
import json

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REPO_PATH = Path(
    os.environ.get(
        "TARGET_REPO",
        PROJECT_ROOT / "sample_repository"
    )
)

REPORTS_PATH = PROJECT_ROOT / "reports"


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

    if not REPO_PATH.exists():
        raise FileNotFoundError(
            f"Repository not found: {REPO_PATH}"
        )

    print("\nAI CHANGE-RISK INTELLIGENCE AGENT")
    print("=" * 45)

    # Check how many commits are available.
    commit_count = run_git_command([
        "git", "rev-list", "--count", "HEAD"
    ]).strip()

    if int(commit_count) >= 2:

        diff_range = ["HEAD~1", "HEAD"]

        changed_files = run_git_command([
            "git", "diff", "--name-only",
            *diff_range
        ]).splitlines()

        statistics = run_git_command([
            "git", "diff", "--numstat",
            *diff_range
        ])

        diff_output = run_git_command([
            "git", "diff", "--unified=0",
            *diff_range
        ])

    else:

        # For single-commit repositories, analyze the initial commit.
        changed_files = run_git_command([
            "git", "diff-tree",
            "--no-commit-id",
            "--name-only",
            "-r",
            "HEAD"
        ]).splitlines()

        statistics = run_git_command([
            "git", "show",
            "--format=",
            "--numstat",
            "HEAD"
        ])

        diff_output = run_git_command([
            "git", "show",
            "--format=",
            "--unified=0",
            "HEAD"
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

    report = {
        "repository": REPO_PATH.name,
        "changed_files": changed_files,
        "total_changed_files": len(changed_files),
        "file_statistics": file_statistics,
        "total_lines_added": len(added_lines),
        "total_lines_deleted": len(deleted_lines),
        "added_code": added_lines,
        "deleted_code": deleted_lines
    }

    REPORTS_PATH.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = REPORTS_PATH / "change_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nCHANGED FILES:")

    for filename in changed_files:
        print(" -", filename)

    print("\nCHANGE STATISTICS:")
    print("Files changed:", len(changed_files))
    print("Lines added:", len(added_lines))
    print("Lines deleted:", len(deleted_lines))

    print("\nREPORT SAVED:")
    print(report_path)

    return report


if __name__ == "__main__":
    analyze_code_changes()
