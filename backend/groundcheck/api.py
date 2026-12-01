"""HTTP adapter for the standalone GroundCheck evaluator."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .checker import MAX_LENGTH, check

LIMIT = int(os.getenv("GROUNDCHECK_MAX_CHARS", str(MAX_LENGTH)))
if not 1 <= LIMIT <= MAX_LENGTH:
    raise ValueError(f"GROUNDCHECK_MAX_CHARS must be between 1 and {MAX_LENGTH}")

Text = Annotated[str, Field(min_length=1, max_length=LIMIT)]
Verdict = Literal["SUPPORTED", "UNSUPPORTED", "CONTRADICTED"]
EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


class CheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reference_text: Text
    answer_text: Text

    @field_validator("reference_text", "answer_text")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must contain non-whitespace text")
        return value


class Claim(BaseModel):
    claim: str
    verdict: Verdict
    evidence: str | None
    explanation: str


class Summary(BaseModel):
    total_claims: int
    supported_count: int
    unsupported_count: int
    contradicted_count: int
    groundedness_score: float


class Evaluation(Summary):
    evaluation_id: UUID
    created_at: datetime
    claims: list[Claim]


class ExpectedClaim(BaseModel):
    claim: str
    verdict: Verdict
    evidence: str | None = None
    reason: str | None = None


class Example(BaseModel):
    id: str
    reference_text: str
    answer_text: str
    expected_claims: list[ExpectedClaim]
    expected_summary: Summary


class Error(BaseModel):
    detail: str


app = FastAPI(title="GroundCheck", version="0.2.0")
origins = os.getenv("GROUNDCHECK_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in origins.split(",") if x.strip()],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = [f"{'.'.join(map(str, error['loc']))}: {error['msg']}" for error in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "; ".join(errors)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/examples", response_model_exclude_none=True)
def examples() -> list[Example]:
    return [Example(id=path.stem, **json.loads(path.read_text(encoding="utf-8")))
            for path in sorted(EXAMPLES.glob("*.json"))]


@app.post("/api/v1/check", responses={422: {"model": Error}})
def evaluate(payload: CheckRequest) -> Evaluation:
    try:
        result = check(payload.reference_text, payload.answer_text)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return Evaluation(evaluation_id=uuid4(), created_at=datetime.now(timezone.utc), **result)
