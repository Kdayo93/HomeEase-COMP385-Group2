"""HomeEase: 20 valid service-request API/database test scenarios.

Run from the project root:
    python tests/evaluate_service_requests.py

Uses a temporary, separate SQLite database. It never changes live demo requests.
"""

import csv
import os
import re
import sys
import tempfile
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from backend.main import app

# Fictional customers and sample requests (no real personal information).
CASES = [
    ("painting", "Paint the living room walls and trim.", "Toronto"),
    ("cleaning", "Deep clean the kitchen and living room.", "Pickering"),
    ("minor repair", "Fix a loose kitchen cabinet door.", "Ajax"),
    ("maintenance", "Check the loose shelves in the hallway.", "Whitby"),
    ("painting", "Repaint the bedroom walls and ceiling.", "Oshawa"),
    ("cleaning", "Complete a move-in cleaning for an apartment.", "Toronto"),
    ("minor repair", "Repair a damaged interior door hinge.", "Pickering"),
    ("maintenance", "Inspect minor wear around a bathroom door.", "Ajax"),
    ("painting", "Touch up paint in the front entrance.", "Whitby"),
    ("cleaning", "Clean the bathroom tiles and kitchen counters.", "Oshawa"),
    ("minor repair", "Secure a loose cupboard handle in the kitchen.", "Toronto"),
    ("maintenance", "Check a loose closet shelf in the bedroom.", "Pickering"),
    ("painting", "Paint the hallway walls near the stairs.", "Ajax"),
    ("cleaning", "Complete a move-out cleaning for a small home.", "Whitby"),
    ("minor repair", "Fix a loose handle on an interior door.", "Oshawa"),
    ("maintenance", "Inspect small maintenance issues in the entryway.", "Toronto"),
    ("painting", "Repaint a home office wall after minor scuffs.", "Pickering"),
    ("cleaning", "Deep clean the dining room and floors.", "Ajax"),
    ("minor repair", "Repair a loose hinge on a bedroom door.", "Whitby"),
    ("maintenance", "Check general non-emergency upkeep in the hallway.", "Oshawa"),
]
NAMES = [
    "Ada", "Bea", "Cara", "Dean", "Emma", "Finn", "Gina", "Hugo", "Iris", "Jane",
    "Kate", "Liam", "Maya", "Noah", "Owen", "Priya", "Quinn", "Rosa", "Sara", "Theo",
]
NORMALIZED = {
    "painting": "Painting", "cleaning": "Cleaning",
    "minor repair": "Minor repair", "maintenance": "Maintenance",
}
STAFF_TOKEN = "local-evaluation-only-secret"


def make_payload(i, item):
    service, description, city = item
    return {
        "service": service,
        "description": description,
        "name": f"Sample {NAMES[i]} Customer",
        "contact": f"sample{i + 1:02d}@example.com",
        "location": f"{100 + i} Example Street, {city}, Ontario",
    }


def main():
    output_dir = ROOT / "tests"
    output_dir.mkdir(exist_ok=True)
    results_file = output_dir / "service_request_benchmark_results.csv"
    summary_file = output_dir / "service_request_benchmark_summary.txt"
    report_file = output_dir / "service_request_benchmark_report_section.md"
    results = []
    references = set()
    safety_results = []

    # Isolate these tests completely from your regular homeease.sqlite3 database.
    with tempfile.TemporaryDirectory(prefix="homeease_service_eval_") as tmp:
        previous_db = os.environ.get("HOMEEASE_DB_PATH")
        previous_token = os.environ.get("HOMEEASE_STAFF_TOKEN")
        os.environ["HOMEEASE_DB_PATH"] = str(Path(tmp) / "evaluation.sqlite3")
        os.environ["HOMEEASE_STAFF_TOKEN"] = STAFF_TOKEN
        try:
            with TestClient(app) as client:
                auth = {"Authorization": f"Bearer {STAFF_TOKEN}"}
                for i, item in enumerate(CASES):
                    payload = make_payload(i, item)
                    start = perf_counter()
                    try:
                        submitted = client.post("/api/service-requests", json=payload)
                        response_ms = round((perf_counter() - start) * 1000, 2)
                        created = submitted.json()
                        ref = created.get("reference_number", "") if isinstance(created, dict) else ""
                        ref_valid = bool(re.fullmatch(r"HE-[0-9A-F]{10}", ref))
                        unique = ref not in references
                        if ref:
                            references.add(ref)
                        readback = client.get(f"/api/staff/requests/{ref}", headers=auth) if ref else None
                        saved = readback.json() if readback is not None and readback.status_code == 200 else {}
                        fields_match = (
                            bool(saved)
                            and saved.get("service") == NORMALIZED[payload["service"]]
                            and saved.get("description") == payload["description"]
                            and saved.get("name") == payload["name"]
                            and saved.get("email") == payload["contact"]
                            and saved.get("location") == payload["location"]
                            and saved.get("status") == "New"
                            and saved.get("reference_number") == ref
                        )
                        passed = submitted.status_code == 201 and ref_valid and unique and fields_match
                        detail = "Saved and verified through staff API" if passed else (
                            f"creation={submitted.status_code}, reference_valid={ref_valid}, "
                            f"unique={unique}, stored_fields_match={fields_match}"
                        )
                    except Exception as e:
                        response_ms, ref, passed, detail = 0.0, "", False, f"{type(e).__name__}: {e}"
                    results.append({
                        "test_id": f"SR{i + 1:02d}", "service": payload["service"],
                        "reference_number": ref, "passed": "PASS" if passed else "FAIL",
                        "response_ms": response_ms, "notes": detail,
                    })
                    print(f"SR{i + 1:02d}/20 | {payload['service']:<12} | {'PASS' if passed else 'FAIL'}")

                # These additional checks do not count toward the 20 valid scenarios.
                valid = make_payload(0, CASES[0])
                invalid_cases = [
                    ("invalid email", {**valid, "contact": "not-an-email"}),
                    ("unsupported service", {**valid, "service": "roof replacement"}),
                    ("too-short description", {**valid, "description": "short"}),
                    ("too-short location", {**valid, "location": "A"}),
                    ("missing customer name", {k: v for k, v in valid.items() if k != "name"}),
                ]
                for label, payload in invalid_cases:
                    response = client.post("/api/service-requests", json=payload)
                    ok = response.status_code == 422
                    safety_results.append((label, ok))

                staff_response = client.get("/api/staff/requests")
                safety_results.append(("staff access without token rejected", staff_response.status_code == 401))
                staff_response = client.get("/api/staff/requests", headers=auth)
                found = staff_response.json().get("requests", []) if staff_response.status_code == 200 else []
                safety_results.append(("all 20 requests visible to authorized staff", len(found) == 20))
        finally:
            if previous_db is None:
                os.environ.pop("HOMEEASE_DB_PATH", None)
            else:
                os.environ["HOMEEASE_DB_PATH"] = previous_db
            if previous_token is None:
                os.environ.pop("HOMEEASE_STAFF_TOKEN", None)
            else:
                os.environ["HOMEEASE_STAFF_TOKEN"] = previous_token

    with results_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)

    passed_count = sum(row["passed"] == "PASS" for row in results)
    percent = passed_count / len(results) * 100
    extra = sum(ok for _, ok in safety_results)
    score_text = (
        "HOME EASE — SERVICE-REQUEST BACKEND EVALUATION\n"
        "==============================================\n"
        "Method: 20 different valid service requests through the FastAPI test client; "
        "confirmed HTTP 201, unique reference, and saved details using an authorized staff API.\n"
        "Database: isolated temporary SQLite file; the project's regular database was NOT changed.\n"
        f"Successful valid requests: {passed_count}/20 = {percent:.1f}%\n"
        f"90% request-completion target: {'MET' if percent >= 90 else 'NOT MET'}\n"
        f"Additional invalid-input/access checks: {extra}/{len(safety_results)} passed\n"
        + "\n".join(f"  {'PASS' if ok else 'FAIL'}: {label}" for label, ok in safety_results)
        + "\n\nLIMITATION: This tests backend submission, validation, persistence, and staff retrieval only. "
          "Customer confirmation and the real frontend-to-backend workflow must be tested separately with Kekelani.\n"
    )
    summary_file.write_text(score_text, encoding="utf-8")
    report_file.write_text(
        "We tested the HomeEase service-request backend with 20 valid fictional customer scenarios. "
        "Each request was submitted through the FastAPI test client and checked for successful submission, "
        "a unique reference number, and correctly saved details retrieved through the authorized staff API. "
        f"{passed_count} of 20 requests were saved correctly ({percent:.1f}%), "
        f"{'meeting' if percent >= 90 else 'not meeting'} the 90% completion target for the backend tests. "
        f"All {extra} of {len(safety_results)} additional validation and staff-access checks passed. "
        "The evaluation used a separate temporary SQLite database. "
        "Testing the complete customer confirmation flow and staff dashboard remains shared integration work.\n",
        encoding="utf-8",
    )
    print("\n" + score_text)
    print("Saved:", results_file)
    print("Saved:", summary_file)
    print("Saved:", report_file)
    if passed_count != 20 or extra != len(safety_results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
