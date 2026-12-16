# HomeEase — Syed backend handoff (read this first)

The **original frontend and Word report are preserved** in this ZIP. My new files are in `backend/`, `rag/knowledge_base/`, `docs/SYED_*` and `tests/syed_*`.

**Run locally on Windows PowerShell** (inside the extracted folder containing `backend`):

```powershell
python -m pip install -r backend/requirements.txt
$env:HOMEEASE_STAFF_TOKEN = "make-up-a-private-long-demo-token"
python -m uvicorn backend.main:app --reload
```

Open **http://127.0.0.1:8000/docs** to try the endpoints. Start another PowerShell terminal in the same folder and run:

```powershell
python -m pytest tests/test_syed_backend.py -q
```

Expected in the supplied development environment: `23 passed`. This has been tested locally, but your Windows environment needs its own verification.

**Read `docs/SYED_HANDOFF_CHECKLIST.md` for what is done and what the two of us still need to connect.** For **free LLM + RAG**, install Ollama and download `qwen2.5:3b`. In PowerShell set `$env:HOMEEASE_LLM_PROVIDER = "ollama"` and `$env:OLLAMA_MODEL = "qwen2.5:3b"` before starting the backend. Otherwise, the default remains retrieval-only. Never share real API keys, staff tokens or private customer records.
