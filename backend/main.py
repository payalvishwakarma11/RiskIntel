
import os
import re
import json
import shutil
import subprocess
import sys

from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


# =====================================
# PROJECT CONFIGURATION
# =====================================

ROOT = Path(__file__).resolve().parent.parent

REPORTS = ROOT / "reports"
DATA = ROOT / "data"
FRONTEND = ROOT / "frontend"

HISTORY_FILE = REPORTS / "analysis_history.json"

LOCAL_REPO = ROOT / "sample_repository"
GITHUB_REPO = DATA / "github_repository"

REPORTS.mkdir(parents=True, exist_ok=True)
DATA.mkdir(parents=True, exist_ok=True)


# =====================================
# FASTAPI APPLICATION
# =====================================

app = FastAPI(
    title="RiskIntel - AI Change-Risk Intelligence Agent",
    description="AI-powered software change risk analysis",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# =====================================
# REQUEST MODEL
# =====================================

class GitHubRequest(BaseModel):
    repo_url: str


# =====================================
# HISTORY MANAGEMENT
# =====================================

def save_analysis_history(report):

    history = []

    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, encoding="utf-8") as file:
                history = json.load(file)
        except (json.JSONDecodeError, OSError):
            history = []

    entry = {
        "id": len(history) + 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "risk_level": report.get("risk_level", "Unknown"),
        "changed_files": report.get("changed_files", []),
        "affected_modules": report.get("affected_modules", []),
        "recommended_tests": report.get("recommended_tests", [])
    }

    history.append(entry)

    with open(HISTORY_FILE, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=4)

    return entry


# =====================================
# PIPELINE EXECUTION
# =====================================

def run_pipeline(command, target_repo):

    env = os.environ.copy()
    env["TARGET_REPO"] = str(target_repo)

    result = subprocess.run(
        [sys.executable, *command],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
        env=env
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr or result.stdout or "Pipeline failed"
        )

    return result.stdout


# =====================================
# COMMON ANALYSIS FUNCTION
# =====================================

def execute_analysis(target_repo):

    if not Path(target_repo).exists():
        raise RuntimeError(
            f"Target repository does not exist: {target_repo}"
        )

    commands = [
        ["analyzer/git_diff.py"],
        ["analyzer/dependency_graph.py"],
        ["rag/ingest.py"],
        # Rebuild the serialized ML model with the exact scikit-learn version
        # installed in this Render runtime before loading it in the agent.
        ["ml/train.py"],
        ["-m", "agent.workflow"]
    ]

    logs = []

    for command in commands:
        output = run_pipeline(command, target_repo)
        logs.append(output)

    report_path = REPORTS / "ai_risk_report.json"

    if not report_path.exists():
        raise RuntimeError("AI risk report was not generated.")

    with open(report_path, encoding="utf-8") as file:
        report = json.load(file)

    history_entry = save_analysis_history(report)

    return {
        "success": True,
        "report": report,
        "history_entry": history_entry,
        "logs": logs
    }


# =====================================
# HOME API
# =====================================

@app.get("/api")
def api_home():

    return {
        "message": "RiskIntel API is running",
        "status": "running",
        "version": "1.0.0"
    }


# =====================================
# HEALTH API
# =====================================

@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "project": "RiskIntel"
    }


# =====================================
# LOCAL REPOSITORY ANALYSIS
# =====================================

@app.post("/api/analyze")
def analyze_repository():

    try:

        result = execute_analysis(LOCAL_REPO)

        result["message"] = (
            "Local repository analysis completed successfully"
        )

        return result

    except subprocess.TimeoutExpired:

        raise HTTPException(
            status_code=504,
            detail="Analysis timed out."
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# =====================================
# GITHUB REPOSITORY ANALYSIS
# =====================================

@app.post("/api/github-analyze")
def analyze_github_repository(request: GitHubRequest):

    url = request.repo_url.strip().rstrip("/")

    parsed = urlparse(url)

    if (
        parsed.scheme != "https"
        or parsed.netloc.lower() != "github.com"
        or parsed.query
        or parsed.fragment
    ):

        raise HTTPException(
            status_code=400,
            detail="Enter a valid public GitHub HTTPS URL."
        )

    if not re.fullmatch(
        r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?",
        parsed.path
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid GitHub repository URL."
        )

    clean_url = url.removesuffix(".git")

    try:

        
        # Create a unique folder for every GitHub analysis
        repo_dir = DATA / (
            "github_repository_" +
            datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
        )

        repo_dir.parent.mkdir(parents=True, exist_ok=True)

        clone = subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "2",
                clean_url,
                str(repo_dir)
            ],
            capture_output=True,
            text=True,
            timeout=180
        )

        if clone.returncode != 0:
            raise RuntimeError(
                "GitHub clone failed: " + clone.stderr
            )

        result = execute_analysis(repo_dir)


        result["repository"] = clean_url

        result["message"] = (
            "GitHub repository analysis completed successfully"
        )

        return result

    except subprocess.TimeoutExpired:

        raise HTTPException(
            status_code=504,
            detail="GitHub repository operation timed out."
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# =====================================
# GET LATEST REPORT
# =====================================

@app.get("/api/report")
def get_report():

    report_path = REPORTS / "ai_risk_report.json"

    if not report_path.exists():

        raise HTTPException(
            status_code=404,
            detail="No analysis report found."
        )

    with open(report_path, encoding="utf-8") as file:
        return json.load(file)


# =====================================
# GET ANALYSIS HISTORY
# =====================================

@app.get("/api/history")
def get_analysis_history():

    if not HISTORY_FILE.exists():
        return []

    try:
        with open(HISTORY_FILE, encoding="utf-8") as file:
            return json.load(file)

    except (json.JSONDecodeError, OSError):
        return []


# =====================================
# SERVE FRONTEND
# =====================================

if not FRONTEND.exists():
    raise RuntimeError("Frontend folder not found.")

app.mount(
    "/",
    StaticFiles(directory=FRONTEND, html=True),
    name="frontend"
)
