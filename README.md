# CodeSmith

> Privacy-first AI incident investigation for Splunk — powered by NEAR AI's Trusted Execution Environment.

[![Splunk](https://img.shields.io/badge/Splunk-10.4-green)](https://splunk.com)
[![NEAR AI](https://img.shields.io/badge/NEAR%20AI-TEE-blue)](https://near.ai)
[![Model](https://img.shields.io/badge/Model-DeepSeek--V4--Flash-purple)](https://cloud-api.near.ai)
[![Track](https://img.shields.io/badge/Track-Security-red)](https://devpost.com)

---

## What It Does

CodeSmith is a native Splunk app that turns a plain English incident description into a complete root cause investigation using 14 AI agents. Every AI call runs inside NEAR AI's Trusted Execution Environment (Intel TDX + NVIDIA TEE) — your log data never reaches Azure OpenAI or any third-party cloud.

**Three panels:**

- **Investigate** — Type an incident. 14 agents generate SPL queries, execute them against real Splunk data, and produce a root cause, timeline, and fix suggestions.
- **SPL Shield** — Scans every SPL query across 4 parallel agents before execution. Catches credential exposure, wildcard resource bombs, RBAC violations, and syntax errors. No native Splunk product does this.
- **Skill Dashboard** — Live Splunk indexes, sourcetypes, and environment patterns built across sessions by the Skill Learner agent.

---

## Architecture

```
Browser (investigate_full.html / spl_shield.html / skill_dashboard.html)
    │
    │  HTTP fetch (JSON)
    ▼
server.py — port 5001
/interview  /decompose  /execute  /correlate  /shield  /stats
    │                                   │
    │                                   │
    ▼                                   ▼
NEAR AI TEE                      Splunk REST API
cloud-api.near.ai/v1             localhost:8089
DeepSeek-V4-Flash                index=main
                                 access_combined
    │
    ▼
lookups/skill_cards.json
lookups/codesmith_stats.json
```

See `architecture_diagram.md` for the full detailed diagram.

---

## Investigation Pipeline

```
Question → /interview → 3 clarifying questions
         → /decompose → 6 targeted SPL queries
         → /shield    → 4 parallel security agents scan every query
         → /execute   → Splunk REST API runs approved queries
         → /correlate → root cause + timeline + fixes
         → Skill Learner (async) → environment patterns stored
```

---

## SPL Shield Agents

| Agent | Method | Catches |
|---|---|---|
| Syntax Agent | AI | Invalid SPL structure |
| Data Exposure Agent | Rules + AI | `password`, `secret`, `token`, `api_key`, `ssn`, `cvv` |
| Resource Agent | Rules + AI | `index=*`, missing time filters, double joins, 90d scans |
| RBAC Agent | Rules + AI | `_audit`, `_introspection`, `_metrics`, `_telemetry` |

Each agent uses **deterministic local rules** for guaranteed detection of known threats + **NEAR AI call** for novel patterns.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, `server.py` on port 5001 |
| AI | NEAR AI Cloud, `deepseek-ai/DeepSeek-V4-Flash`, TEE |
| Data | Splunk REST API, port 8089 |
| Hosting | Splunk `appserver/static/`, XML nav views |
| Persistence | `skill_cards.json`, `codesmith_stats.json` |

---

## Prerequisites

- Splunk Enterprise 10.x (free developer license works)
- Python 3.8+
- NEAR AI account and API key — [sign up at near.ai](https://near.ai)
- Minimum 500MB free disk space on Splunk drive

---

## Installation

### 1. Clone the repo

```bash
git clone https://github.com/yourusername/codesmith-splunk.git
```

### 2. Copy app to Splunk

```powershell
Copy-Item -Recurse -Force "codesmith-splunk\" "C:\Program Files\Splunk\etc\apps\codesmith\"
```

On Linux/Mac:
```bash
cp -r codesmith-splunk/ $SPLUNK_HOME/etc/apps/codesmith/
```

### 3. Install Python dependencies

```bash
pip install requests flask flask-cors
```

### 4. Set your NEAR AI API key

Open `bin/tee/near_ai_client.py` and set:

```python
NEAR_AI_API_KEY = "your_near_ai_api_key_here"
```

Or set as environment variable:
```bash
export NEAR_AI_API_KEY=your_near_ai_api_key_here
```

### 5. Configure Splunk disk space (if needed)

If Splunk disables search at low disk space, add to `$SPLUNK_HOME/etc/system/local/server.conf`:

```ini
[diskUsage]
minFreeSpace = 100
```

### 6. Start the backend server

```bash
cd codesmith-splunk/bin
python server.py
```

Server starts on `http://localhost:5001`

### 7. Restart Splunk

```powershell
& "C:\Program Files\Splunk\bin\splunk.exe" restart
```

### 8. Open CodeSmith

Go to `http://localhost:8000/en-US/app/codesmith/investigate` and click the link to open CodeSmith.

---

## Loading Sample Data

The repo includes 1,237 sample log events covering a checkout API incident (500 errors, latency spike, DB connection exhaustion after a 2pm deployment).

```powershell
& "C:\Program Files\Splunk\bin\splunk.exe" add monitor "codesmith-splunk\sample_data\checkout_incident.log" -index main -sourcetype access_combined -auth admin:yourpassword
```

---

## Project Structure

```
codesmith-splunk/
├── app.conf                          # Splunk app config
├── architecture_diagram.md           # Full architecture diagram
├── README.md
│
├── appserver/
│   └── static/
│       ├── investigate_full.html     # Investigate panel
│       ├── spl_shield.html           # SPL Shield panel
│       ├── skill_dashboard.html      # Skill Dashboard panel
│       └── codesmith.css
│
├── bin/
│   ├── server.py                     # Main backend (port 5001)
│   ├── tee/
│   │   └── near_ai_client.py         # NEAR AI TEE client
│   └── mcp/
│       └── splunk_mcp_client.py      # Splunk REST API client
│
├── default/
│   ├── app.conf
│   └── data/ui/
│       ├── nav/default.xml           # Splunk sidebar nav
│       └── views/
│           ├── investigate.xml
│           ├── spl_shield.xml
│           └── skill_dashboard.xml
│
└── lookups/
    ├── skill_cards.json              # Learned environment patterns
    └── codesmith_stats.json          # Investigation counters
```

---

## Usage

### Investigate an Incident

1. Open the **Investigate** panel
2. Type a plain English incident description
3. Answer the 3 clarifying questions from the Interview Agent
4. Review the 6 generated SPL queries
5. Click **Approve All and Execute**
6. View root cause, timeline, and fix suggestions

**Example question:**
> "Checkout API latency spiked and 500 errors appeared after the 2pm deployment"

### Scan a Query with SPL Shield

1. Open the **SPL Shield** panel
2. Paste any SPL query
3. Click **Scan Query**
4. Review results from all 4 agents

**Example dangerous query to test:**
```spl
index=* earliest=-90d | eval encoded=base64decode(payload) 
| rex field=encoded "password=(?<passwd>\S+)\s+token=(?<api_key>\S+)" 
| join type=outer clientip [search index=_audit]
```

---

## Why NEAR AI TEE

Every existing AI Splunk tool sends your log data to third-party clouds (Azure OpenAI, OpenAI, Google Cloud). For teams under HIPAA, GDPR, or PCI-DSS, this is a non-starter.

NEAR AI's TEE combines Intel TDX and NVIDIA TEE technologies. Your data is processed inside a secure enclave where no one — not the cloud provider, not the model provider, not even NEAR AI — can access it.

---

## Hackathon

Built for the [Splunk AI Hackathon](https://splunk-ai-hackathon.devpost.com) — Security track.

**Submitted by:** Manavjeet Singh
