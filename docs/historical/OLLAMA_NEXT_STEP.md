# Connect the downloaded Qwen 2.5 model to HomeEase

These instructions assume `ollama run qwen2.5:3b` already answered correctly.

1. Close or stop the previous Uvicorn server (`Ctrl+C`).
2. Open a terminal in the project root (the folder containing `backend`).
3. Run the following **in that same terminal**:

```powershell
$env:HOMEEASE_LLM_PROVIDER = "ollama"
$env:OLLAMA_MODEL = "qwen2.5:3b"
$env:HOMEEASE_STAFF_TOKEN = "replace-with-your-own-private-token"  # local test only; change before sharing
python -m uvicorn backend.main:app --reload
```

4. Go to `http://127.0.0.1:8000/api/health`: check `"llm_connected": true`.
5. Go to `http://127.0.0.1:8000/docs`, expand `POST /api/chat`, click `Try it out` and submit:

```json
{"message":"What services does HomeEase offer?","session_id":"ollama-test-1"}
```

6. Check for `"mode": "llm_rag"` and a natural-language response. Save a screenshot.
7. In another terminal run `python -m pytest tests/test_syed_backend.py -q` (expected: **23 passed**).

No cloud API key, ChatGPT subscription or extra pip library is required.
If `llm_connected` is false, run `ollama list`, check if Ollama is open and confirm you extracted and launched **this updated ZIP**, not the older handoff. If `mode` is `retrieval_only`, the AI model was not reached, though document lookup still works.
