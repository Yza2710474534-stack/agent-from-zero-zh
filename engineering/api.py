"""在本机提供笔记证据接口。"""
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from engineering.client import fetch_notes
from engineering.evidence import Selection, select_context
from engineering.reliability import read_with_retry

app = FastAPI(title="学习助手 · 证据接口")


class EvidenceRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=1, max_length=500)
    budget: int = Field(default=160, ge=1, le=2000, strict=True)


class EvidenceResponse(Selection):
    request_id: str
    status: Literal["ready", "no_match", "budget_too_small"]


@app.post("/evidence")
async def evidence(request: EvidenceRequest) -> EvidenceResponse:
    request_id = uuid4().hex
    try:
        result = await read_with_retry(fetch_notes, request.question, request_id)
    except TimeoutError:
        raise HTTPException(504, detail={"request_id": request_id, "message": "笔记工具超时。"})
    except Exception:
        raise HTTPException(502, detail={"request_id": request_id, "message": "笔记工具返回错误。"})
    selection = select_context(result.passages, request.budget)
    status = "ready"
    if not result.passages:
        status = "no_match"
    elif not selection.sources:
        status = "budget_too_small"
    return EvidenceResponse(**selection.model_dump(), request_id=request_id, status=status)
