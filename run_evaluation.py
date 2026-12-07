import time
import csv
import requests

API_URL = "http://127.0.0.1:8000/ask"

RUBRIC = {
    1: (["20", "working days"], ["01_annual_leave_policy"]),
    2: (["5", "31 march"], ["01_annual_leave_policy"]),
    3: (["2", "consecutive working days"], ["02_sick_leave_policy"]),
    4: (["tuesday", "thursday"], ["03_remote_and_hybrid_work_policy"]),
    5: (["21", "days"], ["04_business_travel_policy"]),
    6: (["30", "days"], ["05_expense_reimbursement_policy"]),
    7: (["it", "24"], ["06_it_equipment_and_security_policy"]),
    8: (["400,000"], ["07_learning_and_development_policy"]),
    9: (["10", "working days"], ["08_parental_leave_policy"]),
    10: (["15,000", "5 working days", "compliance"], ["09_code_of_conduct_gifts_policy"]),
    11: (["80,000", "50,000", "finance"], ["04_business_travel_policy", "05_expense_reimbursement_policy"]),
    12: (["150,000", "basic daily rate"], ["07_learning_and_development_policy", "01_annual_leave_policy"]),
}

REFUSAL_IDS = {13, 14, 15}


def evaluate(row, result):
    qid = int(row["id"])

    if qid in REFUSAL_IDS:
        if result["answered"] is False and not result["citations"]:
            return "correct_refusal", ""
        return "missed_refusal", "The supplied policy set does not cover this question."

    if result["answered"] is False:
        return "wrong_refusal", "The supplied policies contain an answer, but the API refused."

    required, docs = RUBRIC[qid]
    answer = result["answer"].lower()
    citation_docs = {c["doc_id"] for c in result["citations"]}

    missing_terms = [term for term in required if term.lower() not in answer]
    missing_docs = [doc for doc in docs if doc not in citation_docs]

    if not missing_terms and not missing_docs:
        return "correct", ""

    problems = []
    if missing_terms:
        problems.append("Missing/incorrect key facts: " + ", ".join(missing_terms))
    if missing_docs:
        problems.append("Missing policy citations: " + ", ".join(missing_docs))

    return "partially_correct", "; ".join(problems)


with open("test_questions.csv", newline="", encoding="utf-8-sig") as source, \
     open("results.csv", "w", newline="", encoding="utf-8") as output:

    reader = csv.DictReader(source)
    fields = ["id", "question", "answered", "answer", "citations", "outcome", "notes"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()

    counts = {"correct": 0, "correct_refusal": 0, "failures": 0}
    rows = list(reader)

    for index, row in enumerate(rows):
        response = None

        for attempt in range(5):
            try:
                response = requests.post(
                    API_URL,
                    json={"question": row["question"]},
                    timeout=60
                )
            except requests.RequestException as exc:
                print(f"Connection error on question {row['id']}: {exc}")
                if attempt == 4:
                    raise SystemExit("Evaluation stopped after connection retries.")
                time.sleep(10)
                continue

            if response.ok:
                break

            error_text = response.text

            if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                wait = 20
                print(
                    f"Gemini quota limit reached on question {row['id']}. "
                    f"Retrying in {wait} seconds..."
                )
                time.sleep(wait)
                continue

            if "503" in error_text or "UNAVAILABLE" in error_text:
                wait = 5 * (2 ** attempt)
                print(
                    f"Gemini temporarily unavailable on question {row['id']}. "
                    f"Retrying in {wait} seconds..."
                )
                time.sleep(wait)
                continue

            print("\nEVALUATION STOPPED")
            print("Question ID:", row["id"])
            print("Question:", row["question"])
            print("HTTP status:", response.status_code)
            print("API response:", error_text)
            raise SystemExit("API request failed.")

        if response is None or not response.ok:
            raise SystemExit(f"Question {row['id']} failed after 5 attempts.")

        result = response.json()
        outcome, notes = evaluate(row, result)

        if outcome == "correct":
            counts["correct"] += 1
        elif outcome == "correct_refusal":
            counts["correct_refusal"] += 1
        else:
            counts["failures"] += 1

        writer.writerow({
            "id": row["id"],
            "question": row["question"],
            "answered": str(result["answered"]).lower(),
            "answer": result["answer"],
            "citations": ";".join(
                f'{c["doc_id"]}#{c["section"]}'
                for c in result["citations"]
            ),
            "outcome": outcome,
            "notes": notes,
        })
        output.flush()

        print(f"Completed question {row['id']}: {outcome}")

        if index < len(rows) - 1:
            time.sleep(6)

print("\nEvaluation summary:", counts)
print("Review results.csv manually before submitting.")
