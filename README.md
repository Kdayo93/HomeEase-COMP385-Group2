# HomeEase — AI-Powered Customer Support Chatbot

COMP 385 AI Capstone | Group 2 | Centennial College | Fall 2026

Kekelani Dayo: frontend, UI/UX, manual integration testing and documentation. Syed Hussain: Python backend, AI/RAG, database and backend evaluation.

## Overview
Integrated local academic prototype for fictional HomeEase Property Services. Customers ask company questions or create, review, edit and confirm service requests. Confirmed requests receive a unique reference and are stored in SQLite. Staff use a server-configured bearer token to retrieve, search, filter and inspect saved requests in a read-only dashboard.

## Setup (Windows PowerShell)
Install Python 3.12 and optionally Ollama. Extract the archive and open a terminal in the folder containing `backend` and `frontend`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For local AI, start Ollama and download the model:

```powershell
ollama pull qwen2.5:3b
$env:HOMEEASE_LLM_PROVIDER = 'ollama'
$env:OLLAMA_MODEL = 'qwen2.5:3b'
```

Set a private staff token and start the server in the same terminal:

```powershell
$env:HOMEEASE_STAFF_TOKEN = 'replace-with-your-own-private-token'
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Replace the example token before running. Environment variables must be set in the launching terminal; `.env.example` is a reference only and is not automatically loaded. Without Ollama or a configured cloud model, company questions can use retrieval-only fallback. No cloud key is required for Ollama.

- Customer chat: http://127.0.0.1:8000/
- Staff dashboard: http://127.0.0.1:8000/staff.html
- Health: http://127.0.0.1:8000/api/health
- API documentation: http://127.0.0.1:8000/docs

Do not open the HTML directly or use Live Server. Enter the configured token on the staff page and click Sign in / Refresh. Re-enter it to refresh. Sign out clears displayed records. The database is created automatically at `database/homeease.sqlite3`; the submission starts with no saved customer records. Use fictional data only.

## Architecture
HTML/CSS/JavaScript frontend served by FastAPI; `/api/chat` uses TF-IDF/cosine similarity over five company Markdown documents and optionally Ollama Qwen 2.5 3B. The request wizard calls `/api/service-requests` only on confirmation. Server-side Pydantic validation precedes SQLite storage. Staff endpoints require a bearer token. The optional cloud provider uses `OPENAI_API_KEY` and `OPENAI_MODEL` when Ollama is not selected.

## Verification
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_syed_backend.py tests/test_syed_ai_improvements.py -q
```
33 automated cases passed in the submission preparation environment. These include mocked model calls, not a fresh live-model evaluation. Historical benchmark results in `tests/`: 34/40 correct answers (85%), 40/40 within ten seconds, mean 0.47 seconds; 20/20 valid backend requests completed. Manual integration evidence is documented separately in the technical report.

Demo: ask about services, start a request, enter fictional details, edit if desired, confirm, record the reference, sign into staff dashboard and search for it. Verify sign-out and invalid-token rejection. After server restart, authenticate again and verify saved records. Do not blindly retry an ambiguous submission failure; check staff records first.

## Limitations and future improvements
Read-only staff dashboard; no status editing, individual staff accounts, production authentication, persistent chat history or appointment booking. AI answers can be inaccurate; retrieval fallback is available. Improve error messages, live connectivity indicator, response wording, timestamp display and authentication styling. Future work includes stronger authentication, HTTPS, rate limiting, idempotent submissions, accessibility/mobile verification and broader AI evaluation. Local academic use only.

## Folders
- `frontend/`: integrated customer and staff interfaces
- `backend/`: API, validation, database and AI/RAG logic
- `rag/knowledge_base/`: fictional company documents
- `database/`: runtime database location
- `tests/`: automated tests and historical evaluation evidence
- `docs/`: architecture and supporting documentation (some historical planning notes)

The final technical report is a separate submission deliverable. Historical test CSVs are retained as evidence, not a replacement for the final report's manual test register.
