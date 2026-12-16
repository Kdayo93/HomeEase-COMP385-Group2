# HomeEase handoff — who does what next?

## Already in the received ZIP (Kekelani)
- Customer chatbot HTML/CSS/JavaScript with a demo-only service-request wizard and confirmation.
- Staff dashboard HTML/CSS/JavaScript with six **hard-coded fictional** requests.
- Word technical-report draft, frontend screenshots, and frontend testing notes.

## Added for Syed in this handoff ZIP
- `backend/main.py`, `rag.py`, `llm.py`, `db.py`: basic API, document retrieval, optional LLM integration, and database storage.
- `rag/knowledge_base/*.md`: five **fictional** company documents; agree their policies and coverage as a team.
- `backend/README.md`: simple Windows instructions and API examples.
- `backend/knowledge_base_analysis.py`: measured overview of the company documents.
- `docs/SYED_SYSTEM_ARCHITECTURE.png` and `.dot`: architecture diagram and editable source.
- `docs/SYED_AI_BACKEND_REPORT_SECTIONS.md`: methodology, AI capability, architecture, EDA, implementation, preliminary testing, research summary, and references to paste into technical report.
- `tests/test_syed_backend.py`: 23 passed local automated tests (including 3 mocked Ollama checks).

## Shared tasks **not done yet** (don't mark finished in the report)
1. Agree that the fictional service areas, hours, and policies in `rag/knowledge_base` are acceptable.
2. Connect Kekelani's chat UI to `POST /api/chat` for answers. Her local service-request wizard can remain in place, but after CONFIRM it must call `POST /api/service-requests` with the existing fields `service`, `description`, `name`, `contact`, `location`. Only show a reference number **after** the API returns 201.
3. Connect staff dashboard to the authenticated `GET /api/staff/requests`. Do not embed a server secret in public frontend JavaScript. Plan a suitable demo login/session flow together.
4. Use locally installed Ollama `qwen2.5:3b` as the free LLM provider. The integration code is included and covered by mocked tests; **real Ollama answers on the student computer still require manual verification** with `/api/health` and `/api/chat`. No cloud API key is needed.
5. Run a combined evaluation of **at least 40 company questions, 20 valid request scenarios and response timing** to check your proposal targets. Save the actual outputs and screenshots.
6. Update the original `HomeEase_COMP385_GROUP2_Technical_Report.docx` as a group, including actual combined results and the architecture image. The original report was **not modified** in this ZIP.

## One inconsistency in the received files
The CSV files in `tests/frontend_test_cases.csv` and `tests/staff_dashboard_test_cases.csv` still say *Not tested*, while the Word technical report documents several actual browser test passes (dated November 16, 2026). Kekelani should reconcile the CSV results with her evidence so the final files agree. The Word report also has placeholders for literature review, exploratory analysis, methodology, bibliography, AI/backend tests, and conclusions.

## Please don't oversell what is complete
- Locally tested: basic API behavior and persistence, offline retrieval, and mocked cloud/local LLM success/failure.
- Still unverified: actual Ollama response quality/timing on the student computer, real user login, complete frontend-backend integration, and proposal performance targets.
- This is suitable as a **local academic prototype**, not a production service for real customers.
