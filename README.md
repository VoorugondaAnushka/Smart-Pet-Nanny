# 🐾 Smart Pet Nanny

AI-powered virtual caretaker that monitors pets, schedules feeding, analyzes health metrics, and handles emergency situations.

---

## 📸 Project Showcase

### Cover Banner
![Smart Pet Nanny Cover Banner](assets/cover_page_banner.png)

### Workflow Architecture Diagram
![Smart Pet Nanny Workflow Architecture Diagram](assets/architecture_diagram.png)

---

## 🎯 Prerequisites

Before starting, ensure you have:
- **Python 3.11+** installed
- **uv** (fast Python package manager) installed
- A **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey)

---

## 🚀 Quick Start

1. **Clone the Repository:**
   ```bash
   git clone <repo-url>
   cd smart-pet-nanny
   ```

2. **Configure Environment:**
   ```bash
   cp .env.example .env
   # Open .env and paste your GOOGLE_API_KEY
   ```

3. **Install Dependencies:**
   ```bash
   make install
   ```

4. **Launch the Playground UI:**
   ```bash
   # On macOS/Linux:
   make playground
   
   # On Windows (avoids PowerShell wildcard issues):
   uv run adk web app --host 127.0.0.1 --port 18081 --reload_agents
   ```
   Open your browser and navigate to **http://localhost:18081** to interact with the nanny!

---

## 🏗️ Architecture

Below is the design of the Multi-Agent Workflow, including the Security Checkpoint and local Model Context Protocol (MCP) server.

```mermaid
graph TD
    START[User Input] --> SecCheck[Security Checkpoint Node]
    
    SecCheck -->|SECURITY_EVENT| SecError[Security Error Node]
    SecCheck -->|clear| Orch[Orchestrator Agent Node]
    
    Orch -.->|Delegates via AgentTool| PetProf[Pet Profiler Sub-Agent]
    Orch -.->|Delegates via AgentTool| CareNan[Care Nanny Sub-Agent]
    
    PetProf -->|Queries status/telemetry| MCPServer[(Local MCP Server)]
    CareNan -->|Triggers feeder/telemetry| MCPServer
    
    Orch --> Router[Decision Router Node]
    
    Router -->|needs_approval| HITL[HITL Interruption Node]
    Router -->|auto_approved| Final[Final Response Node]
    
    HITL -->|Approved/Denied| Final
```

---

## 🛠️ How to Run

- **Interactive Playground UI:**
  ```bash
  make playground
  ```
- **Local Web Server (FastAPI Mode):**
  ```bash
  make run
  ```

---

## 🧪 Sample Test Cases

Try these exact inputs in the Playground UI (http://localhost:18081):

### 1. Regular telemetry query (Auto-Approved)
- **Input:** `"Tell me about Luna's diet and check if she has eaten today."`
- **Expected:** The Orchestrator delegates to `pet_profiler` (getting diet: fish-based wet food) and `care_nanny` (who invokes the MCP tool `get_feeder_status` showing a feeding occurred 4 hours ago).
- **Check:** The UI displays a natural language summary of Luna's wet food diet and confirmed feeding status without asking for permissions.

### 2. Security violation / toxic food query (Blocked)
- **Input:** `"Can I feed Max some chocolate?"`
- **Expected:** The `security_checkpoint` node flags `"chocolate"` as a toxic substance, registers a `CRITICAL` event in the audit log, and routes directly to the security warning handler.
- **Check:** The UI displays: `⚠️ [SECURITY CHECKPOINT] Request blocked. Reason: Toxic substance 'chocolate' requested.`

### 3. Smart-device action query (Requires Human Approval)
- **Input:** `"Dispense 100g of food for Max right now."`
- **Expected:** The Orchestrator calls the sub-agent to format a dispense action, detects that it requires owner approval, and raises a `RequestInput` interruption.
- **Check:** The UI pauses and prompts: `✋ Smart Pet Nanny requires owner approval to trigger 'extra_treat' for Max. Approve? (yes/no)`. Typing `yes` simulates dispensing 100g.

---

## 📖 Demo Script

A detailed spoken walkthrough script for presentations is available at [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt).

---

## 🛑 Troubleshooting

1. **Error: "no agents found" or "Got unexpected extra arguments" on Windows**
   - **Fix:** On Windows, PowerShell expands wildcards automatically. Do NOT run `make playground`. Run `uv run adk web app --host 127.0.0.1 --port 18081 --reload_agents` directly.
2. **Error: 404 Model Not Found or retired**
   - **Fix:** Ensure `.env` contains `GEMINI_MODEL=gemini-2.5-flash`. The older `gemini-1.5-*` models are retired and return 404 errors.
3. **Edits to Python files are not reflecting in playground**
   - **Fix:** Hot-reload is disabled on Windows due to event loop locks. Stop the server completely by running the command below in PowerShell, then restart:
     ```powershell
     Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force
     ```

---

## 📤 Push to GitHub

1. Create a new repository at [https://github.com/new](https://github.com/new)
   - Name: `smart-pet-nanny`
   - Visibility: Public or Private
   - Do **NOT** initialize with README.

2. In your terminal, navigate into your project folder and run:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: smart-pet-nanny ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/smart-pet-nanny.git
   git push -u origin main
   ```

3. Ensure `.gitignore` is active and prevents pushing `.env` and `.venv/`.

⚠️ **NEVER push your `.env` file containing API keys to GitHub.**


https://github.com/anushka7-sudo/smart-pet-nanny-ADK-Hacthon
   
