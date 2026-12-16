"""HomeEase capstone AI accuracy + latency benchmark (Python standard library only).

Run from the HomeEase project root, with Ollama + FastAPI running:
  python tests/benchmark_homeease_ai.py run --limit 3   # optional short check
  python tests/benchmark_homeease_ai.py run             # finish all 40
  python tests/benchmark_homeease_ai.py grade           # human review, y/n
  python tests/benchmark_homeease_ai.py summary         # report-ready summary

No service requests are saved by this script. Questions use fictional company facts.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
TEST_DIR = ROOT / 'tests'
QUESTION_FILE = TEST_DIR / 'ai_benchmark_questions.csv'
RESULT_FILE = TEST_DIR / 'ai_benchmark_results.csv'
SUMMARY_FILE = TEST_DIR / 'ai_benchmark_summary.txt'
REPORT_FILE = TEST_DIR / 'ai_benchmark_report_section.md'
DEFAULT_BASE = 'http://127.0.0.1:8000'
FIELDS = ['id', 'category', 'question', 'expected_answer_or_facts', 'actual_answer',
          'mode', 'sources', 'response_seconds', 'http_status', 'error',
          'correct_1_or_0', 'reviewer_notes', 'test_time_utc']


def load_csv(path):
    with path.open('r', encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def save_results(items):
    # Write to a temporary file then replace the CSV, so each completed test is preserved.
    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp = RESULT_FILE.with_name(RESULT_FILE.name + '.tmp')
    with temp.open('w', encoding='utf-8-sig', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=FIELDS, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(items)
    temp.replace(RESULT_FILE)


def fetch_json(url, payload=None, timeout=15):
    headers = {'Accept': 'application/json'}
    data = None
    method = 'GET'
    if payload is not None:
        data = json.dumps(payload).encode('utf-8')
        headers['Content-Type'] = 'application/json'
        method = 'POST'
    request = Request(url, data=data, headers=headers, method=method)
    with urlopen(request, timeout=timeout) as response:
        body = response.read().decode('utf-8')
        return response.status, json.loads(body)


def run(base, limit):
    questions = load_csv(QUESTION_FILE)
    if len(questions) != 40:
        sys.exit(f'Expected exactly 40 questions; found {len(questions)}.')
    existing = load_csv(RESULT_FILE) if RESULT_FILE.exists() else []
    recorded_ids = {r['id'] for r in existing}

    try:
        status, health = fetch_json(base + '/api/health')
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        sys.exit(f'Cannot reach HomeEase backend at {base}. Start Uvicorn first. Details: {exc}')
    if status != 200 or health.get('status') != 'ok':
        sys.exit(f'Health check failed: {health}')
    print(f"Backend OK | knowledge-base chunks: {health.get('knowledge_base_sections')}")
    if not health.get('llm_connected'):
        sys.exit('LLM not connected. Start Ollama, set HOMEEASE_LLM_PROVIDER=ollama, '
                 'and restart the backend before benchmarking.')

    remaining = [q for q in questions if q['id'] not in recorded_ids]
    if not remaining:
        print('All 40 questions already recorded. Run: python tests/benchmark_homeease_ai.py grade')
        return
    if limit is not None:
        remaining = remaining[:limit]

    print('Warming up Qwen with one unscored question (excluded from timings)...', flush=True)
    try:
        warm_status, warm_data = fetch_json(base + '/api/chat',
            {'message': 'What services does HomeEase offer?', 'session_id': 'benchmark-warmup'},
            timeout=150)
    except (OSError, ValueError) as exc:
        sys.exit(f'Warm-up failed: {exc}')
    if warm_status != 200 or warm_data.get('mode') != 'llm_rag':
        sys.exit(f"Warm-up did not use live LLM + RAG (mode={warm_data.get('mode')}). "
                 'Check Ollama/server logs before starting.')
    print('Warm-up complete. Beginning real question tests.\n', flush=True)

    # Keep saved results in the original question order, even if a previous run was interrupted.
    results_by_id = {r['id']:r for r in existing}
    try:
        for question in remaining:
            q_id = question['id']
            print(f"[{q_id}/Q40] {question['question']}", flush=True)
            start = time.perf_counter()
            http_status = ''
            reply, mode, source_list, error = '', '', '', ''
            try:
                code, data = fetch_json(base + '/api/chat',
                    {'message': question['question'], 'session_id': f'benchmark-{q_id}'},
                    timeout=150)
                http_status = str(code)
                reply = str(data.get('reply',''))
                mode = str(data.get('mode',''))
                source_list = '; '.join(
                    str(s.get('document','')) + ': ' + str(s.get('section',''))
                    for s in data.get('sources',[]) if isinstance(s, dict)
                )
            except HTTPError as exc:
                http_status = str(exc.code)
                error = f'HTTP error {exc.code}'
            except (URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
                error = f'{type(exc).__name__}: {exc}'
            duration = time.perf_counter() - start
            item = {
                **question, 'actual_answer': reply, 'mode': mode, 'sources': source_list,
                'response_seconds': f'{duration:.3f}', 'http_status': http_status,
                'error': error, 'correct_1_or_0': '', 'reviewer_notes': '',
                'test_time_utc': datetime.now(timezone.utc).isoformat(timespec='seconds')
            }
            results_by_id[q_id] = item
            save_results([results_by_id[q['id']] for q in questions if q['id'] in results_by_id])
            print(f"  {duration:.2f}s | mode={mode or 'ERROR'} | HTTP={http_status or '-'} | saved\n", flush=True)
    except KeyboardInterrupt:
        print('\nStopped early. Completed questions are saved. Run the same command to resume.')
        return
    count = len(results_by_id)
    print(f'{count}/40 recorded in {RESULT_FILE.relative_to(ROOT)}')
    print('Next: python tests/benchmark_homeease_ai.py grade')


def grade():
    if not RESULT_FILE.exists():
        sys.exit('No saved answers. Run: python tests/benchmark_homeease_ai.py run')
    results = load_csv(RESULT_FILE)
    if not results:
        sys.exit('No saved answers.')
    print('Review each response against expected company facts.\n'
          'Enter y only if accurate, supported by knowledge base, and free of invented claims.\n'
          'Enter n for incorrect/unsupported claims or API failures; s = skip; q = quit.\n'
          'Responses may be worded differently from the expected facts.\n')
    for i, result in enumerate(results, start=1):
        if result['correct_1_or_0'] in ('1', '0'):
            continue
        print('='*75)
        print(f"{i}/40 | {result['id']} ({result['category']})")
        print('QUESTION:', result['question'])
        print('EXPECTED:', result['expected_answer_or_facts'])
        print('ACTUAL:', result['actual_answer'] or '(no answer)')
        print('MODE:', result['mode'], '| SECONDS:', result['response_seconds'])
        if result['error']:
            print('ERROR:', result['error'])
        while True:
            response = input('Correct and grounded? [y/n/s/q]: ').strip().lower()
            if response in ('y', 'n', 's', 'q'):
                break
            print('Enter y, n, s or q.')
        if response == 'q':
            print('Review saved. Resume with the same grade command.')
            return
        if response == 's':
            continue
        result['correct_1_or_0'] = '1' if response == 'y' else '0'
        if response == 'n':
            result['reviewer_notes'] = input('Optional short reason (Enter to skip): ').strip()
        save_results(results)
    print('\nHuman review saved. Run: python tests/benchmark_homeease_ai.py summary')


def summary():
    if not RESULT_FILE.exists():
        sys.exit('No saved results yet. Run the benchmark first.')
    questions = load_csv(QUESTION_FILE)
    results = load_csv(RESULT_FILE)
    expected_total = len(questions)
    measured = len(results)
    reviewed = sum(r['correct_1_or_0'] in ('0', '1') for r in results)
    correct = sum(r['correct_1_or_0'] == '1' for r in results)
    durations = [float(r['response_seconds']) for r in results if r.get('response_seconds')]
    within10 = sum(t <= 10.0 for t in durations)
    modes = Counter(r.get('mode') or 'error' for r in results)
    errors = sum(bool(r.get('error')) or r.get('http_status') != '200' for r in results)
    lines = [
        'HOME EASE — AI ACCURACY AND RESPONSE-TIME EVALUATION',
        '='*54,
        'Model: local Ollama, qwen2.5:3b; Python FastAPI; RAG using TF-IDF/cosine similarity.',
        'Method: 40 predefined company questions; one warm-up query excluded;',
        'sequential POST /api/chat calls; wall-clock seconds measured client-side;',
        'manual review of answers against the five approved HomeEase documents.',
        f'Questions completed: {measured}/{expected_total}',
        f'Answers manually reviewed: {reviewed}/{expected_total}',
        f'Correct grounded answers so far: {correct}',
        f'Responses within 10.0 seconds so far: {within10}/{expected_total}',
        f'LLM + RAG mode: {modes.get("llm_rag",0)}/{measured}',
        f'HTTP/network errors: {errors}',
    ]
    if durations:
        lines.extend([
            f'Mean response time: {statistics.mean(durations):.2f} s',
            f'Median response time: {statistics.median(durations):.2f} s',
            f'Max response time: {max(durations):.2f} s',
        ])
    ready = measured == expected_total and reviewed == expected_total
    if ready:
        accuracy_pct = 100 * correct/expected_total
        time_pct = 100 * within10/expected_total
        acc_ok = correct >= 34
        time_ok = within10 >= 36
        lines.extend([
            '', 'FINAL EVALUATION (all 40 responses recorded and checked)',
            f'Answer accuracy: {correct}/40 = {accuracy_pct:.1f}% | 85% target: {"MET" if acc_ok else "NOT MET"}',
            f'Response time <=10 s: {within10}/40 = {time_pct:.1f}% | 90% target: {"MET" if time_ok else "NOT MET"}',
            'Note: the separate 90% service-request completion target must be tested independently.',
        ])
        paragraph = (
            'We tested the HomeEase chatbot using 40 questions based on its five fictional '
            'company documents. The backend used Ollama with Qwen 2.5 (3B) and the project\'s '
            'TF-IDF/cosine-similarity retrieval system. After a warm-up question, we measured '
            'the response time for each API call and manually checked the answers against the '
            'approved company information. '
            f'{correct} of 40 answers were accurate and company-grounded ({accuracy_pct:.1f}%), '
            f'{"meeting" if acc_ok else "not meeting"} our 85% accuracy target. '
            f'{within10} of 40 responses arrived within 10 seconds ({time_pct:.1f}%), '
            f'{"meeting" if time_ok else "not meeting"} the 90% response-time target. '
            f'{modes.get("llm_rag",0)} responses used the reported llm_rag mode. '
            'These results cover backend question answering only; service-request completion '
            'and complete frontend integration need separate testing.'
        )
    else:
        lines.append('\nSTATUS: INCOMPLETE — do not report a final accuracy percentage until all 40 are tested and reviewed.')
        paragraph = ('Benchmarks are still in progress. The final accuracy and response-time '
                     'results must be added once all 40 questions have been tested and reviewed.')
    lines.extend(['', 'REPORT-READY WORDING', paragraph])
    summary_text = '\n'.join(lines) + '\n'
    SUMMARY_FILE.write_text(summary_text, encoding='utf-8')
    REPORT_FILE.write_text('## AI Accuracy and Response-Time Evaluation\n\n' + paragraph + '\n', encoding='utf-8')
    print(summary_text)
    print(f'Saved summary: {SUMMARY_FILE.relative_to(ROOT)}')
    print(f'Saved report paragraph: {REPORT_FILE.relative_to(ROOT)}')


def main():
    parser=argparse.ArgumentParser(description='HomeEase local chatbot benchmark.')
    parser.add_argument('action', choices=('run', 'grade', 'summary'))
    parser.add_argument('--base-url', default=DEFAULT_BASE,
                        help='FastAPI base URL (default http://127.0.0.1:8000)')
    parser.add_argument('--limit', type=int, default=None,
                        help='Optional number of additional questions to test (e.g. --limit 3)')
    args=parser.parse_args()
    if args.limit is not None and args.limit <= 0:
        parser.error('--limit must be positive')
    if args.action == 'run': run(args.base_url.rstrip('/'), args.limit)
    elif args.action == 'grade': grade()
    elif args.action == 'summary': summary()


if __name__ == '__main__':
    main()
