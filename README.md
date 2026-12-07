# Company Policy Q&A Assistant (RAG)

A FastAPI service that answers employee questions using only the ten supplied Kestrel Nova policy files. It uses local sentence-transformer embeddings + FAISS retrieval and Google Gemini for grounded answer generation.

## 1. Requirements

- Python 3.10 or newer
- Internet access for installing packages, downloading the embedding model on first run, and calling Gemini
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

The Gemini API currently offers a free tier for eligible models, with usage limits and terms. Review the current [Gemini API pricing and data-use details](https://ai.google.dev/gemini-api/docs/pricing). Do not put your key in source code or commit `.env`.

## 2. Install (Windows PowerShell)

```powershell
cd company_policy_qa
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and replace `put_your_key_here` with your Gemini API key.

## 3. Start the API

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The first startup downloads the sentence-transformer embedding model. The API then loads and indexes policy sections in memory.

## 4. Check the service

Open http://127.0.0.1:8000/health. Expected response:

```json
{"status":"ok"}
```

Interactive API docs: http://127.0.0.1:8000/docs

## 5. Ask a question

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/ask `
  -ContentType "application/json" `
  -Body '{"question":"How much paternity leave do I get?"}'
```

Every answered response includes at least one citation. Citation quotes are checked against the exact source section before they are returned. If the model does not provide a verifiable quote, the API refuses rather than returning an uncited answer.

## 6. Run the 15-question evaluation

Keep the API running in one terminal. Open a second terminal in this folder, activate the virtual environment, then run:

```powershell
python run_evaluation.py
```

This creates `results.csv` with one row per test question. The rubric checks key facts and expected policy documents, and correctly expects refusals for questions 13â€“15 because the supplied policy set does not discuss pension contributions, pets in the office, or employee stock-option vesting.

**Important:** Review all rows in `results.csv` before submission. Automated keyword checks are a first-pass aid, not a substitute for checking the full answer and exact citation quote against the source policies.

## 7. API contract

- `GET /health` -> `{"status":"ok"}`
- `POST /ask` body -> `{"question":"..."}`
- `POST /ask` response -> `question`, `answered`, `answer`, `citations`
- Question length: 1â€“1000 characters
- Default port: 8000 (configurable with `APP_PORT`)
- Refusals use `answered: false` and `citations: []`
- Invalid input is rejected by FastAPI with HTTP 422; internal failures return HTTP 500.

## 8. Evaluation summary


## Evaluation Summary

The system was evaluated using the 15 questions supplied with the assignment.

| Outcome | Count |
|---|---:|
| Correct answers | 12 |
| Correct refusals | 3 |
| Partially correct | 0 |
| Incorrect | 0 |
| Wrong refusals | 0 |
| Missed refusals | 0 |
| **Total questions** | **15** |

**Overall evaluation: 15/15 successful (100%).**

The system correctly answered all questions supported by the supplied policy documents and refused questions whose answers were not contained in those documents.

Results are recorded in `results.csv`.


