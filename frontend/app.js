
const API_URL = "";

async function requestAnalysis(endpoint, buttonId, loadingText, successText) {
    const button = document.getElementById(buttonId);
    const message = document.getElementById("message");

    if (!button || !message) return;

    button.disabled = true;
    const originalText = button.textContent;
    button.textContent = loadingText;

    message.className = "";
    message.textContent = "AI is analyzing your repository. Please wait...";

    try {
        const response = await fetch(`${API_URL}${endpoint}`, {
            method: "POST"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Analysis failed");
        }

        if (!data.report) {
            throw new Error("Analysis report was not returned.");
        }

        displayReport(data.report);

        message.className = "success";
        message.textContent = successText;

        await loadHistory();

    } catch (error) {
        message.className = "error";
        message.textContent = "Error: " + error.message;
    } finally {
        button.disabled = false;
        button.textContent = originalText;
    }
}

function analyzeRepository() {
    return requestAnalysis(
        "/api/analyze",
        "analyzeBtn",
        "Analyzing...",
        "Local repository analysis completed successfully!"
    );
}

async function analyzeGitHub() {
    const input = document.getElementById("githubUrl");
    const button = document.getElementById("githubAnalyzeBtn");
    const message = document.getElementById("message");

    const repoUrl = input.value.trim();

    if (!repoUrl) {
        message.className = "error";
        message.textContent = "Please enter a GitHub repository URL.";
        return;
    }

    button.disabled = true;
    const originalText = button.textContent;
    button.textContent = "Analyzing GitHub...";

    message.className = "";
    message.textContent = "Cloning and analyzing GitHub repository...";

    try {
        const response = await fetch(`${API_URL}/api/github-analyze`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ repo_url: repoUrl })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "GitHub analysis failed");
        }

        if (!data.report) {
            throw new Error("Analysis report was not returned.");
        }

        displayReport(data.report);

        message.className = "success";
        message.textContent =
            data.message || "GitHub repository analysis completed!";

        await loadHistory();

    } catch (error) {
        message.className = "error";
        message.textContent = "Error: " + error.message;
    } finally {
        button.disabled = false;
        button.textContent = originalText;
    }
}

async function loadReport() {
    try {
        const response = await fetch(`${API_URL}/api/report`);

        if (!response.ok) return;

        const report = await response.json();
        displayReport(report);

    } catch (error) {
        console.log("No previous report available.");
    }
}

function displayReport(report) {
    document.getElementById("riskLevel").textContent =
        report.risk_level || "--";

    document.getElementById("changedFiles").textContent =
        report.changed_files?.length ?? 0;

    document.getElementById("affectedModules").textContent =
        report.affected_modules?.length ?? 0;

    document.getElementById("testCount").textContent =
        report.recommended_tests?.length ?? 0;

    const riskExplanation = document.getElementById("riskExplanation");

    if (riskExplanation) {
        riskExplanation.textContent =
            report.risk_explanation || "No risk explanation available.";
    }

    renderList("changedList", report.changed_files, "No changed files detected.");
    renderList("impactList", report.affected_modules, "No affected modules detected.");
    renderList("testList", report.recommended_tests, "No test recommendations available.");

    const evidenceList = document.getElementById("evidenceList");

    if (!evidenceList) return;

    evidenceList.innerHTML = "";

    const evidence = report.supporting_evidence || [];

    if (evidence.length === 0) {
        evidenceList.textContent = "No supporting documentation available.";
    } else {
        evidence.forEach(item => {
            const element = document.createElement("div");
            element.className = "result-item";

            const title = document.createElement("p");
            title.textContent = item.document || "Documentation";

            const score = document.createElement("small");
            score.textContent =
                "Relevance: " + (item.relevance_score ?? "N/A");

            element.append(title, score);
            evidenceList.appendChild(element);
        });
    }
}

function renderList(elementId, values, emptyMessage) {
    const container = document.getElementById(elementId);

    if (!container) return;

    container.innerHTML = "";

    if (!Array.isArray(values) || values.length === 0) {
        container.textContent = emptyMessage;
        return;
    }

    values.forEach(value => {
        const item = document.createElement("div");
        item.className = "result-item";

        item.textContent = typeof value === "string"
            ? value
            : JSON.stringify(value);

        container.appendChild(item);
    });
}

async function loadHistory() {
    const historyList = document.getElementById("historyList");

    if (!historyList) return;

    try {
        const response = await fetch(`${API_URL}/api/history`);

        if (!response.ok) {
            throw new Error("Unable to load history");
        }

        const history = await response.json();
        historyList.innerHTML = "";

        if (!Array.isArray(history) || history.length === 0) {
            historyList.textContent = "No previous analysis available.";
            return;
        }

        history.slice().reverse().forEach(record => {
            const item = document.createElement("div");
            item.className = "result-item";

            const date = record.timestamp
                ? new Date(record.timestamp).toLocaleString()
                : "Date unavailable";

            const changedCount = record.changed_files?.length ?? 0;

            item.textContent =
                `#${record.id} | ${date} | Risk: ${record.risk_level} | Changed Files: ${changedCount}`;

            historyList.appendChild(item);
        });

    } catch (error) {
        historyList.textContent = error.message;
    }
}

window.addEventListener("DOMContentLoaded", () => {
    loadReport();
    loadHistory();
});
