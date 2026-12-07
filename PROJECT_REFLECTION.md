# Project Reflection: Company Policy Q&A Assistant

## 1. Project Overview

The Company Policy Q&A Assistant is a Retrieval-Augmented Generation (RAG) application built with Python and FastAPI. Its purpose is to answer employee questions using the supplied company policy documents.

The application retrieves relevant policy sections and provides them to a cloud-based language model to generate a response. Answers are grounded in the retrieved policy content and include citations identifying the source document, section and supporting quotation.

When the supplied documents do not contain sufficient information to answer a question, the assistant is designed to refuse rather than invent an answer.

The main technologies used are:

- **Python:** Core application logic.
- **FastAPI:** REST API implementation.
- **Sentence Transformers:** Text embeddings for policy retrieval.
- **FAISS:** Similarity search over policy sections.
- **Google Gemini:** Cloud-based language model.
- **Pydantic:** Request and response validation.

The application exposes a health-check endpoint (`GET /health`) and a question-answering endpoint (`POST /ask`).

## 2. Evaluation Results

The assistant was evaluated using the 15 questions supplied with the assignment.

| Outcome | Number |
|---|---:|
| Correct answers | 12 |
| Correct refusals | 3 |
| Partially correct | 0 |
| Incorrect | 0 |
| Wrong refusals | 0 |
| Missed refusals | 0 |
| **Total** | **15** |

The assistant answered questions supported by the policy documents and correctly refused questions about pension contributions, bringing dogs to the office and employee stock-option vesting because the supplied documents did not cover those topics.

The evaluation results are recorded in `results.csv`. Some questions were tested separately after API quota limitations interrupted the evaluation run.

## 3. Where the Assistant Failed and Challenges Encountered

### API availability and quota limitations

One significant challenge was the availability of the external Gemini API. During testing, the free-tier request quota was exhausted, and some requests returned quota-related errors or temporary service-unavailability responses.

This interrupted the automated evaluation process and required some remaining questions to be tested separately.

### Retrieval limitations

The quality of a RAG response depends on retrieving the correct policy sections. If relevant information is not retrieved, the language model may not have enough evidence to produce a complete answer.

Questions involving multiple policies are particularly challenging. For example, the hotel expense question requires information from both the business travel policy and the expense reimbursement policy.

### Unsupported questions

The assistant cannot answer every possible employee question. Some topics, including pension contributions, office pets and stock-option vesting, were not addressed in the supplied documents.

The system is designed to refuse these questions instead of making unsupported assumptions.

## 4. Improvements I Would Make

Several improvements could make the application more reliable and useful:

1. **Improve retrieval quality:** Experiment with chunk sizes, overlap, embedding models and retrieval thresholds to improve the selection of relevant policy sections.
2. **Improve multi-document reasoning:** Strengthen retrieval and answer generation for questions requiring information from multiple policies.
3. **Add more robust evaluation:** Expand the test dataset and introduce more systematic checks for factual accuracy, citation correctness and refusal behaviour.
4. **Improve API resilience:** Add controlled retries, timeouts and fallback handling for external language-model service failures.
5. **Add monitoring and logging:** Record retrieval results, API errors and response times to make debugging easier.
6. **Improve deployment:** Containerize the application and deploy it to a cloud hosting service for easier access and testing.

## 5. Known Limitations

- The assistant's knowledge is limited to the policy documents supplied with the assignment.
- The quality of answers depends on the relevance and completeness of retrieved policy sections.
- The language model depends on an external API, which may experience outages, rate limits or quota restrictions.
- Citation validation checks that generated quotations appear in the retrieved evidence, but this does not guarantee that every answer is fully correct.
- The current evaluation uses only 15 supplied questions, which is a relatively small test set.
- The application has not been evaluated against a large collection of real employee questions.

## 6. Conclusion

This project demonstrates how Retrieval-Augmented Generation can be used to build a policy question-answering assistant with source citations and refusal behaviour.

The evaluation recorded 15 successful outcomes across the supplied test questions, including 12 correct answers and 3 correct refusals.

The most important lesson from this project is that a useful RAG assistant must do more than generate fluent answers. It must retrieve relevant evidence, ground its responses in that evidence, provide verifiable citations and acknowledge when the available information is insufficient.
