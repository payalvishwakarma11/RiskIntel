# RiskIntel – AI Change-Risk Intelligence Agent

RiskIntel is an AI-powered software change analysis system designed to identify potential risks in code changes before they lead to production issues.

It analyzes Git changes, identifies affected components, predicts regression risks using Machine Learning, retrieves relevant technical knowledge using RAG, and recommends suitable tests through an AI agent workflow.

The project provides a web-based dashboard where users can analyze repositories and view risk reports, affected modules, recommended tests, and analysis history.

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [Running the Project](#running-the-project)
- [Using RiskIntel](#using-riskintel)
- [API Endpoints](#api-endpoints)
- [Running Tests](#running-tests)
- [Future Enhancements](#future-enhancements)

## Project Overview

Software changes can introduce unexpected bugs and affect multiple components of an application. Manually identifying these risks can be time-consuming.

RiskIntel helps automate this process by analyzing code changes and providing useful insights, including:

- Changed files and code components.
- Potentially affected modules.
- Predicted regression risk.
- Risk explanations and supporting evidence.
- Recommended test cases.
- Historical analysis reports.

The goal is to help developers understand the possible impact of code changes and make better testing decisions.

## Key Features

**1. Git Change Analysis**

Analyzes Git changes and identifies modified files and code sections.

**2. Dependency Analysis**

Examines relationships between project components to identify potentially affected modules.

**3. Machine Learning Risk Prediction**

Uses a Machine Learning model to estimate the regression risk associated with code changes.

**4. RAG-Based Knowledge Retrieval**

Retrieves relevant technical information from the available knowledge base to support risk analysis.

**5. AI Agent Workflow**

Uses LangGraph to coordinate the analysis process and generate recommendations.

**6. Risk Explanation and Evidence**

Provides explanations and supporting information to help developers understand the predicted risk.

**7. Test Recommendations**

Suggests relevant tests based on the analyzed changes and affected components.

**8. GitHub Repository Analysis**

Provides an API endpoint to analyze a GitHub repository.

**9. Analysis History**

Stores and displays previous analysis results.

**10. Web Dashboard**

Provides a simple interface to view analysis results, risk levels, affected modules, recommended tests, and history.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| FastAPI | Backend API |
| HTML | Dashboard structure |
| CSS | Dashboard styling |
| JavaScript | Frontend functionality |
| Git | Version control and change analysis |
| Scikit-learn | Machine Learning |
| LangGraph | AI agent workflow |
| RAG | Knowledge retrieval |
| Uvicorn | Backend server |
| Pytest | API testing |

## Project Structure

```text
RiskIntel/
│
├── agent/
│   ├── __init__.py
│   └── workflow.py
│
├── analyzer/
│   ├── __init__.py
│   ├── git_diff.py
│   └── dependency_graph.py
│
├── backend/
│   ├── __init__.py
│   └── main.py
│
├── data/
│   └── Repository and analysis data
│
├── ml/
│   └── Machine Learning model files
│
├── rag/
│   ├── __init__.py
│   ├── ingest.py
│   └── knowledge_base.txt
│
├── reports/
│   └── Generated analysis reports
│
├── sample_repository/
│   └── Sample project for analysis
│
├── tests/
│   └── test_api.py
│
├── index.html
├── style.css
├── app.js
├── requirements.txt
├── .gitignore
└── README.md
```

*Note: This structure describes the intended organization of the project. Keep only the folders and files that are actually present in your repository.*

## Installation and Setup

Follow these steps to run RiskIntel on your local machine.

### 1. Prerequisites

Make sure you have installed:

- Python 3.10 or later
- Git
- Visual Studio Code
- A modern web browser
- VS Code Live Server extension (for running the frontend)

### 2. Clone the Repository

Open your terminal and run:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Move into the project directory:

```bash
cd RiskIntel
```

Replace `YOUR_GITHUB_REPOSITORY_URL` with your actual GitHub repository URL.

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Virtual Environment

**Windows – Command Prompt:**

```bash
.venv\Scripts\activate
```

**Windows – PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### 5. Install Dependencies

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install the required packages:

```bash
pip install -r requirements.txt
```

Check installed dependencies:

```bash
pip check
```

## Running the Project

RiskIntel consists of a FastAPI backend and a web-based frontend.

### 1. Start the Backend

From the project's root directory, run:

```bash
uvicorn backend.main:app --reload
```

The backend will run at:

```text
http://127.0.0.1:8000
```

### 2. Verify Backend

Open the following URL in your browser:

```text
http://127.0.0.1:8000
```

To access interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Start the Frontend

1. Open the RiskIntel project folder in VS Code.
2. Open `index.html`.
3. Right-click and select **Open with Live Server**.
4. The RiskIntel dashboard will open in your browser.

Make sure the frontend API URL in `app.js` points to your running backend:

```javascript
const API_URL = "http://127.0.0.1:8000";
```

Keep the backend running while using the dashboard.

## Using RiskIntel

1. Start the FastAPI backend.
2. Open the frontend dashboard using Live Server.
3. Select the local repository analysis option or enter a GitHub repository URL.
4. Start the analysis.
5. The system processes code changes and related dependencies.
6. View the predicted risk level and risk explanation.
7. Review affected modules and supporting evidence.
8. Check recommended test cases.
9. View previous analyses in the history section.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Check application status |
| GET | `/api/health` | Check backend health |
| POST | `/api/analyze` | Analyze a local repository |
| POST | `/api/github-analyze` | Analyze a GitHub repository |
| GET | `/api/report` | Retrieve the latest analysis report |
| GET | `/api/history` | Retrieve analysis history |

Interactive API documentation is available at:

`http://127.0.0.1:8000/docs`

## Running Tests

To run the API tests, execute:

```bash
python -m pytest tests/test_api.py -v
```

This runs the available automated tests for the backend API.

## Future Enhancements

- Advanced Machine Learning models for improved risk prediction.
- Support for private GitHub repositories.
- More detailed dependency and impact analysis.
- Integration with CI/CD pipelines.
- Automated test execution.
- Improved risk visualization and reporting.
- Support for additional version control platforms.

## Conclusion

RiskIntel aims to make software change analysis more intelligent and efficient by combining Git analysis, dependency mapping, Machine Learning, RAG, and AI agent workflows.

It helps developers identify potential regression risks, understand code impact, and make informed testing decisions before deploying software changes.

---

**Project Name:** RiskIntel – AI Change-Risk Intelligence Agent  
**Category:** Artificial Intelligence | Machine Learning | Software Engineering  
**Backend:** Python, FastAPI  
**Frontend:** HTML, CSS, JavaScript