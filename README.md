# Social Coding Collaboration App (IT26210 DEVASC Capstone — Topic #10)

Hello Sir!

A Python Flask REST API and CI/CD ChatOps collaboration platform that centralizes feature proposal tracking, repository health telemetry via the GitHub REST API, and automated deployment notifications via the Cisco Webex Teams REST API.

---

## System Architecture

```text
+-------------------------------------------------------------------------+
|                        Developer & Git Workflow                         |
|  Lanze (Scrum Lead)   |   Arvey (API & Docs)   |   Ram (QA & Jenkins)   |
+------------------------------------+------------------------------------+
                                     | git push / Pull Request
                                     v
+-------------------------------------------------------------------------+
|                    GitHub Repository & Kanban Board                     |
|           MushTroqua/devasc-social-coding-app (main branch)              |
+------------------------------------+------------------------------------+
                                     | Poll SCM (1-min interval)
                                     v
+-------------------------------------------------------------------------+
|                       Jenkins CI/CD Pipeline                            |
|  1. Checkout -> 2. Venv & Pip -> 3. Pytest -> 4. Health -> 5. Webex     |
+--------------------+------------------------------------+---------------+
                     | Inbound REST (JSON)                | Outbound HTTPS
                     v                                    v
+------------------------------------+  +---------------------------------+
|      Flask Application (app.py)    |  |   Cisco Webex Teams Space       |
|  - /api/health                     |  |   (DEVASC-Capstone-ChatOps)     |
|  - /api/features                   |  |   Automated Markdown Cards      |
|  - /api/github/repo & /commits     |  +---------------------------------+
|  - /api/deployments                |                    ^
|  - /api/collaboration/stats        |--------------------+
+--------------------+---------------+   Outbound HTTPS
                     | Outbound HTTPS
                     v
+------------------------------------+
|       GitHub REST API v3           |
|  ([api.github.com/repos/](https://api.github.com/repos/)...)        |
+------------------------------------+
```

---

## Scope Notes & Architectural Boundaries
* **Included:** Python 3 Flask REST API (Application Factory pattern), outbound HTTPS integrations (`requests`) to GitHub REST API v3 and Cisco Webex Teams API, `pytest` unit test suite with JUnit XML reporting, 5-column GitHub Projects Kanban workflow, and declarative Jenkins CI/CD automation.
* **Excluded:** Device-level network programmability protocols (**NETCONF**, **RESTCONF**, and **YANG** data models) and Cisco IOS XE/NX-OS infrastructure automation are explicitly out of scope for this software collaboration platform.

---

## Local Setup & Execution

### 1. Clone & Create Virtual Environment
```bash
git clone [https://github.com/MushTroqua/devasc-social-coding-app.git](https://github.com/MushTroqua/devasc-social-coding-app.git)
cd devasc-social-coding-app
python -m venv venv
```

Activate the virtual environment:
* **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
* **Linux / macOS:** `source venv/bin/activate`

### 2. Install Dependencies & Configure Environment
```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root (never commit `.env` to Git):
```env
WEBEX_ACCESS_TOKEN=<your_webex_bot_token>
WEBEX_ROOM_ID=<your_webex_room_id>
GITHUB_TOKEN=<your_github_pat>
GITHUB_OWNER=MushTroqua
GITHUB_REPO=devasc-social-coding-app
```

### 3. Run the Flask Server & Unit Tests
```bash
# Start local development server on [http://127.0.0.1:5000](http://127.0.0.1:5000)
python app.py

# Run pytest suite with JUnit XML output
pytest -v --junitxml=test-results.xml
```

---

## REST API Endpoint Reference

| Method | Endpoint | Description | Request Body / Params | Success Status |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | Service metadata and available route directory | None | `200 OK` |
| `GET` | `/api/health` | Liveness and UTC timestamp health check | None | `200 OK` |
| `GET` | `/api/features` | List all tracked feature proposals | None | `200 OK` |
| `POST` | `/api/features` | Register a new feature proposal | `{"title": "...", "author": "...", "status": "..."}` | `201 Created` |
| `GET` | `/api/github/repo` | Fetch live repository metadata from GitHub API | None | `200 OK` |
| `GET` | `/api/github/commits` | Fetch recent commit history from GitHub API | Optional `?limit=5` | `200 OK` |
| `POST` | `/api/deployments` | Record deployment event and dispatch Webex alert | `{"environment": "prod", "version": "1.0.0", "deployed_by": "..."}` | `201 Created` |
| `GET` | `/api/collaboration/stats` | Aggregated feature, deployment, and contributor metrics | None | `200 OK` |

---

## Jenkins CI/CD Setup Instructions

1. **Provision Jenkins (Docker):**
   ```bash
   docker run -d --name devasc-jenkins -p 8080:8080 -p 50000:50000 -v jenkins_home:/var/jenkins_home jenkins/jenkins:lts-jdk17
   docker exec -u 0 devasc-jenkins apt-get update
   docker exec -u 0 devasc-jenkins apt-get install -y python3 python3-venv python3-pip curl git
   ```
2. **Plugins:** Install **Pipeline**, **GitHub Integration**, and **JUnit** via **Manage Jenkins -> Plugins**.
3. **Global Credentials:** Add three **Secret text** credentials under **Manage Jenkins -> Credentials -> System -> Global credentials**:
   * `webex-bot-token` — Webex Bot Access Token
   * `webex-room-id` — Target Webex Space ID (`DEVASC-Capstone-ChatOps`)
   * `github-pat-token` — GitHub Personal Access Token
4. **Multibranch Pipeline Job:**
   * Create a **Multibranch Pipeline** pointing to `https://github.com/MushTroqua/devasc-social-coding-app.git`.
   * Under **Scan Multibranch Pipeline Triggers**, enable **Periodically if not otherwise run** set to **1 minute** (`* * * * *`).
   * Merges to `main` automatically run `pytest`, verify `/api/health`, and execute `python -m services.webex_notifier` to post a deployment card to Webex Teams.

---

## Team Roles & Contributors
* **Lanze Gabriele D. Ibañez** — Scrum Leader & Lead Python Developer
* **Arvey** — Recorder, Python Developer & API Integration Specialist
* **Ram Banglos** — QA / Testing & Jenkins CI/CD Engineer