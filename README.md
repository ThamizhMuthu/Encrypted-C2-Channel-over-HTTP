# Encrypted C2 Demo — Educational VAPT Project
> **For educational and lab use only.**

## Architecture

```
Agent  ──────[AES-256-GCM encrypted HTTP POST]──────► Server (Flask)
               {"data": "<base64 token>"}               │
                                                         ├─ SQLite DB
Agent  ◄─────[AES-256-GCM encrypted response]─────────  │   agents
               {"data": "<base64 token>"}                │   commands
                                                         │   results
                                                         │   beacons
                                                         └─ Dashboard
```

## Encryption Details

| Property      | Value                                         |
|---------------|-----------------------------------------------|
| Algorithm     | AES-256-GCM (Galois/Counter Mode)             |
| Key size      | 256 bits (32 bytes)                           |
| Nonce         | 96 bits (12 bytes), **random per message**    |
| Auth tag      | 128 bits (16 bytes), appended by library      |
| Key model     | Shared symmetric key (pre-shared)             |
| Key storage   | `data/secret.key` (base64), embedded in agent |
| Wire format   | `{"data": "<base64(nonce‖ct‖tag)>"}`          |
| Integrity     | GCM auth-tag (authenticated encryption)       |

What is encrypted: agent_id, hostname, platform, command_id, result, command text, status
  
What remains visible: HTTP method, URL path, Host header, Content-Type header

## Setup

```bash
pip install flask cryptography
python run.py          # starts server on http://0.0.0.0:8080
```

## Generate an Agent

1. Open http://127.0.0.1:8080/create-agent
2. Set the Server URL and beacon interval
3. Click **Generate Agent Code** and download `agent.py`
4. On the target machine: `pip install cryptography && python agent.py`

## Build Standalone Binary (Nuitka)

```bash
pip install nuitka
python agent_build.py agent.py
```

The binary bundles `cryptography` and all dependencies. No Python installation
required on the target machine.

## Beacon Statistics

The dashboard shows per-agent beacon timing statistics:

| Metric          | Description                                              |
|-----------------|----------------------------------------------------------|
| Avg Interval    | Mean seconds between consecutive in-session beacons     |
| Std Dev         | Sample standard deviation of intervals                  |
| Risk (rule)     | Std Dev < 0.5 → HIGH · < 2.0 → MEDIUM · ≥ 2.0 → LOW   |

Session boundaries (gaps > 5 min) are **excluded** automatically so a server
restart does not contaminate the statistics.

## Jitter

The agent sleeps for `BEACON_INTERVAL × U(0.8, 1.2)` seconds (uniform ±20 %).  
Higher jitter → higher Std Dev → lower risk classification.

## Project Files

```
cdac-encryp-c2/
├── common/
│   ├── __init__.py
│   └── crypto.py          ← AES-256-GCM encrypt/decrypt + key management
├── agent/
│   └── agent_template.py  ← Agent template (crypto embedded inline)
├── server/
│   ├── __init__.py
│   ├── app.py             ← Flask routes, decrypt checkin, encrypt response
│   └── db.py              ← SQLite helpers + beacon stats calculation
├── templates/
│   ├── base.html
│   ├── dashboard.html     ← Live stats dashboard
│   ├── agents.html        ← Agent list with beacon stats
│   ├── commands.html      ← Command queue & results
│   └── create_agent.html  ← Agent generator
├── agent_build.py         ← Nuitka compilation helper
├── run.py                 ← Server entry point
└── requirements.txt
```
