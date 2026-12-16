# Syed's HomeEase backend (small academic prototype)

Run these commands from the project root (folder containing `frontend`, `backend`, `rag`):

```powershell
python -m pip install -r backend/requirements.txt
$env:HOMEEASE_STAFF_TOKEN = "replace-with-a-long-random-demo-token"
python -m uvicorn backend.main:app --reload
```

Visit **http://127.0.0.1:8000/docs** to try the endpoints without changing Kekelani's frontend. Health: **http://127.0.0.1:8000/api/health**.

## Free, local LLM with Ollama (recommended)

Install Ollama for Windows and run `ollama pull qwen2.5:3b` once. It requires no paid plan or cloud API key. Ollama must be running on your computer.

In **the PowerShell terminal where you will start the backend**, run:

```powershell
$env:HOMEEASE_LLM_PROVIDER = "ollama"
$env:OLLAMA_MODEL = "qwen2.5:3b"
$env:HOMEEASE_STAFF_TOKEN = "your-private-demo-token"
python -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/api/health`: `llm_connected` should be `true` when the local Ollama service and requested model are detected. Then use `/docs` and submit `POST /api/chat` with `{"message":"What services does HomeEase offer?"}`. A successful local AI response has `"mode":"llm_rag"`. This means the local model was called using retrieved company context; it does **not** prove the answer is always correct. Test accuracy and timing separately.

If you see `retrieval_only`, check Ollama with `ollama list` and `http://127.0.0.1:11434/api/tags` and verify the PowerShell variables are set in the terminal that launches the backend. `retrieval_fallback` means the AI request failed but the document search still worked. The first AI response may be slower while the model loads.

No extra pip dependencies are required for the Ollama connection. Keep any staff token private; do not put it in frontend JavaScript.

*Optional alternative:* The previous `OPENAI_API_KEY` and `OPENAI_MODEL` cloud configuration remains supported when `HOMEEASE_LLM_PROVIDER` is not set; it is **not required** for the local Ollama setup.

## Endpoints

- `GET /api/health` – confirms backend is running and shows whether LLM settings are present.
- `POST /api/chat` – `{"message":"What services do you offer?", "session_id":"demo-1"}`. Returns `reply`, `intent`, `sources`, `mode`. The session ID is currently accepted but no chat history is saved.
- `POST /api/service-requests` – sends fields from Kekelani's UI, **after the user confirms**. Returns a saved `reference_number`.
- `GET /api/staff/requests` and `GET /api/staff/requests/{reference_number}` – use `Authorization: Bearer YOUR_STAFF_TOKEN` header. No token configured = access disabled.

Example service request JSON (fake information only):

```json
{
  "service": "cleaning",
  "description": "Deep cleaning of the kitchen and living room",
  "name": "Demo Customer",
  "contact": "demo.customer@example.com",
  "location": "123 Sample Street, Pickering, ON"
}
```

The database is created automatically at `database/homeease.sqlite3`. Don't put actual personal information in the prototype. To reset demo requests, stop the server and delete that file. It is excluded by `.gitignore`.

## Test

```powershell
python -m pytest tests/test_syed_backend.py -q
python backend/knowledge_base_analysis.py
```

## Current boundaries

- The integrated frontend is served by FastAPI and uses the chat, request and staff APIs. See the root README for setup.
- `POST /api/service-requests` performs server-side validation, but it currently trusts the caller to submit only after showing confirmation. The integrated frontend enforces confirmation. Do not deploy a public production service without additional user/session protections, rate limiting, HTTPS, privacy policy and appropriate authentication.
- Staff authorization here is a simple server-side bearer token for a local demonstration, **not a complete user login system**. Never put the staff token inside publicly served JavaScript or GitHub.
- Retrieval uses **TF-IDF text vectors**, not dense neural semantic embeddings. This reduces dependencies for a small fictional knowledge base. If your professor requires transformer embeddings, that would be a separate upgrade.
- Historical AI benchmarks are in tests/; manual integration evidence is in the final report.
