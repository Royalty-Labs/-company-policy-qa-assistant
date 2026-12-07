from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from google.genai import errors as genai_errors

from .config import POLICY_DIR
from .retrieval import PolicyRetriever
from .answering import PolicyAnswerer
from .schemas import AskRequest, AskResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        retriever = PolicyRetriever(POLICY_DIR)
        app.state.answerer = PolicyAnswerer(retriever)
        app.state.startup_error = None
    except Exception as exc:
        app.state.answerer = None
        app.state.startup_error = str(exc)
    yield


app = FastAPI(
    title="Company Policy Q&A Assistant",
    version="1.0.0",
    description="RAG assistant grounded only in the supplied Kestrel Nova policy documents.",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": "Invalid request. The question must be a string containing 1 to 1000 characters."},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": str(exc.detail)},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error."},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    if app.state.answerer is None:
        raise HTTPException(status_code=500, detail="Assistant unavailable.")

    try:
        return app.state.answerer.ask(request.question)
    except genai_errors.APIError as exc:
        if exc.code == 429:
            raise HTTPException(
                status_code=429,
                detail="The AI service quota has been exceeded. Please try again later.",
            )
        raise HTTPException(
            status_code=502,
            detail="The AI service is temporarily unavailable.",
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Question answering failed.",
        )
