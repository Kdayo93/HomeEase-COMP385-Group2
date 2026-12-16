# HomeEase — AI Answer Accuracy and Response-Time Evaluation

## Purpose

This evaluates the **existing** HomeEase `POST /api/chat` endpoint using 40 questions grounded in the five sample company knowledge-base documents. It does **not** evaluate the service-request API, frontend usability or full end-to-end integration.

- **Accuracy target:** At least 34 correct, company-grounded responses out of 40 (85%).
- **Response-time target:** At least 36 out of 40 responses received within 10.0 seconds (90%).
- **Model:** Ollama with `qwen2.5:3b`.
- **Retrieval:** TF-IDF and cosine similarity, as implemented in `backend/rag.py`.
- **Data:** 40 fictional-company questions in `tests/ai_benchmark_questions.csv`; no actual customer data.

## 1. Put files into the HomeEase project

Copy `tests/benchmark_homeease_ai.py` and `tests/ai_benchmark_questions.csv` into your existing `tests/` folder. Keep your current frontend, backend and report unchanged. The tester uses only Python's built-in libraries.

## 2. Start HomeEase using the local LLM

In **Terminal 1**, at the project root containing `backend`:

```powershell
$env:HOMEEASE_LLM_PROVIDER = "ollama"
$env:OLLAMA_MODEL = "qwen2.5:3b"
python -m uvicorn backend.main:app
```

Ollama itself must be installed and running, and `qwen2.5:3b` must be downloaded. Check `http://127.0.0.1:8000/api/health` and look for `"llm_connected": true`.

## 3. Run the benchmark in a different terminal

In **Terminal 2**, inside the **same** project root:

Optional 3-question trial:

```powershell
python tests/benchmark_homeease_ai.py run --limit 3
```

Then complete the remaining questions (previous results are kept and skipped):

```powershell
python tests/benchmark_homeease_ai.py run
```

The script runs one unscored LLM warm-up query to reduce the cold-start effect, sends one API request at a time, records how many seconds each takes, and saves results after every question. Network/HTTP errors are also recorded. If stopped with Ctrl+C, rerun `run` to continue without losing completed answers.

**Do not** alter the 40 questions mid-run. Test under the same computer/model conditions, with no large competing programs if possible. If you intentionally change model or system settings and rerun the full evaluation, delete or archive the old `tests/ai_benchmark_results.csv` first; don't mix results from different conditions.

## 4. Review whether each answer was accurate

Run:

```powershell
python tests/benchmark_homeease_ai.py grade
```

For each question, the script displays the **expected facts** and the **actual answer**.

- Press `y` only if the answer matches the approved company information, is relevant, and does not make up facts.
- Press `n` for factually incorrect answers, unsupported claims, missing important facts, or errors.
- Press `s` to skip a question temporarily, or `q` to stop and resume later.
- The answer can use different words from the expected answer and still be correct.
- For questions about information **not** in the documents, a clear statement that the answer cannot be verified is correct. Made-up phone numbers, emails, holiday hours, or services are incorrect.
- Consider asking your teammate to double-check borderline judgments.

Marks are saved in `tests/ai_benchmark_results.csv` under `correct_1_or_0`; `1` = correct, `0` = incorrect.

## 5. Generate the score and report wording

```powershell
python tests/benchmark_homeease_ai.py summary
```

This writes:

- `tests/ai_benchmark_results.csv` — every question, expected facts, full reply, seconds, response mode, sources, and manual grade.
- `tests/ai_benchmark_summary.txt` — totals, mean/median time, and whether each target is met.
- `tests/ai_benchmark_report_section.md` — short text for the existing AI/backend test results section of the group Word report.

The script **does not claim a final score** until all 40 questions have responses and manual grades.

## 6. Add evidence to the report

Keep a screenshot of the terminal showing the final benchmark summary. Add the final `ai_benchmark_results.csv` as a testing appendix if needed. Copy the report-ready paragraph into **Section 6.2 (AI and Backend Testing)**, keeping the original group-report styles.

If response times miss the target, report the actual result without changing it to a pass. Local CPU/GPU speed and Ollama inference affect timing. These results measure **local API response time**, not production hosting performance.

## What remains outside this test

The **90% successful service-request completion target** should be tested separately using at least 20 valid service-request scenarios after the shared frontend/backend integration. Confirm that customers review the details before submitting, records are saved, and staff can view them securely. This question-answering benchmark does not prove that requirement.
