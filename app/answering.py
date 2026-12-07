import json
from google import genai
from google.genai import types
from .config import GEMINI_API_KEY, GEMINI_MODEL, MIN_SIMILARITY, TOP_K
from .schemas import AskResponse, Citation

REFUSAL = "The policy documents do not contain information about this."

class PolicyAnswerer:
    def __init__(self, retriever):
        if not GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not configured. Add it to your .env file.")
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.retriever = retriever

    def ask(self, question: str) -> AskResponse:
        hits = self.retriever.search(question, top_k=TOP_K)
        if not hits or hits[0][0] < MIN_SIMILARITY:
            return AskResponse(question=question, answered=False, answer=REFUSAL, citations=[])

        evidence = []
        for i, (score, chunk) in enumerate(hits):
            evidence.append({
                "evidence_id": i,
                "doc_id": chunk.doc_id,
                "section": chunk.section,
                "text": chunk.text,
                "similarity": round(score, 4)
            })

        prompt = f"""
You are an employee policy Q&A assistant.
Answer questions using ONLY the supplied company policy evidence.
Never use outside knowledge, assumptions, or invented policy details.

ANSWER COMPLETENESS:
- Read the entire question carefully before answering.
- Identify every separate part of the question.
- Answer ALL parts that are explicitly supported by the evidence.
- Do not omit important details such as dates, deadlines, amounts,
  percentages, approval requirements, exceptions, or consequences.
- When a question gives a monetary amount and the policy gives a
  percentage or formula, calculate the actual monetary result.
- Show the calculation briefly, including the final amount.
- Do not merely repeat the percentage when the question asks
  how much money is owed.
- Use all relevant evidence sections, even if they come from
  different policy documents.
- For questions involving multiple conditions or scenarios, explain
  each relevant condition separately.
- If multiple policies are needed, use evidence from all relevant
  policy sections and cite each source.
- If only part of a question is supported, answer only the supported
  part and clearly state that the remaining information is not
  specified in the supplied policies.

CITATIONS:
- Every factual statement must be supported by one or more citations.
- Each citation must use an evidence_id from the supplied evidence.
- Each quote must be copied character-for-character from that
  evidence text.
- Keep quotes concise but sufficient to support the answer.
- Never invent a citation or policy quotation.

REFUSAL:
- If none of the question can be answered from the evidence,
  return answered=false.
- Do not refuse a question when the supplied evidence supports
  an answer.
- For a refusal, use exactly this answer:
  "{REFUSAL}"
- Refusals must have an empty citations array.

Return ONLY valid JSON with this exact shape:
{{
  "answered": true,
  "answer": "complete plain-language answer",
  "citations": [
    {{"evidence_id": 0, "quote": "exact text copied from the evidence"}}
  ]
}}

For refusal use:
{{"answered": false, "answer": "{REFUSAL}", "citations": []}}

QUESTION:
{question}

EVIDENCE:
{json.dumps(evidence, ensure_ascii=False)}
"""
        response = self.client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.0,
            ),
        )
        try:
            payload = json.loads(response.text)
        except Exception as exc:
            raise RuntimeError("LLM returned invalid JSON.") from exc

        if payload.get("answered") is not True:
            return AskResponse(question=question, answered=False, answer=REFUSAL, citations=[])

        valid_citations = []
        for item in payload.get("citations", []):
            evidence_id = item.get("evidence_id")
            quote = item.get("quote", "")
            if not isinstance(evidence_id, int) or evidence_id < 0 or evidence_id >= len(evidence):
                continue
            source = evidence[evidence_id]
            # Enforce verbatim citation text from the cited policy section.
            if quote and quote in source["text"]:
                valid_citations.append(Citation(
                    doc_id=source["doc_id"],
                    section=source["section"],
                    quote=quote
                ))

        # Never return an answer without at least one verified citation.
        if not valid_citations:
            return AskResponse(question=question, answered=False, answer=REFUSAL, citations=[])

        answer = str(payload.get("answer", "")).strip()
        if not answer:
            return AskResponse(question=question, answered=False, answer=REFUSAL, citations=[])
        return AskResponse(
            question=question, answered=True, answer=answer, citations=valid_citations
        )



