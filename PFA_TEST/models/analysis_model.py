from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


# ── Inbound (from Spring Boot) ────────────────────────────────────────────────

class AnalysisRequest(BaseModel):
    """
    Payload sent by Spring Boot to POST /analyses.
    Spring Boot serialises the Python source file and its name into this shape.
    """
    filename: str
    code: str


# ── Sub-documents ─────────────────────────────────────────────────────────────

class ComplexityItem(BaseModel):
    function: str
    value: int


class StyleIssue(BaseModel):
    line: int
    message: str


# ── Outbound (returned to Spring Boot / stored in MongoDB) ────────────────────

class AnalysisResponse(BaseModel):
    """
    Full analysis result. The `id` field maps to MongoDB's _id as a string
    so Spring Boot can reference individual records later.
    """
    id: Optional[str] = Field(default=None, description="MongoDB document _id as hex string")
    filename: str
    score: int
    complexity: List[ComplexityItem]
    style_issues: List[StyleIssue]
    duplication_pct: int
    analyzed_at: datetime


# ── MongoDB document helper ───────────────────────────────────────────────────

def build_document(
    filename: str,
    score: int,
    complexity: List[dict],
    style_issues: List[dict],
    duplication_pct: int,
) -> dict:
    """
    Constructs the raw dict that gets inserted into MongoDB.
    Keeping it as a plain dict lets Motor serialise BSON types natively.
    """
    return {
        "filename": filename,
        "score": score,
        "complexity": complexity,
        "style_issues": style_issues,
        "duplication_pct": duplication_pct,
        "analyzed_at": datetime.utcnow(),
    }


def document_to_response(doc: dict) -> AnalysisResponse:
    """Converts a MongoDB document (with _id) into an AnalysisResponse."""
    return AnalysisResponse(
        id=str(doc["_id"]),
        filename=doc["filename"],
        score=doc["score"],
        complexity=[ComplexityItem(**c) for c in doc["complexity"]],
        style_issues=[StyleIssue(**s) for s in doc["style_issues"]],
        duplication_pct=doc["duplication_pct"],
        analyzed_at=doc["analyzed_at"],
    )
