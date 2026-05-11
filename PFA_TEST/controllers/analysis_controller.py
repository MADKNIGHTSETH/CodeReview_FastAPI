from fastapi import APIRouter, HTTPException, status
from bson import ObjectId
from bson.errors import InvalidId
from typing import List

from database import get_database
from models.analysis_model import (
    AnalysisRequest,
    AnalysisResponse,
    build_document,
    document_to_response,
)
from services.analysis_service import run_full_analysis

router = APIRouter(prefix="/analyses", tags=["analyses"])

COLLECTION = "analyses"


# ── POST /analyses ─────────────────────────────────────────────────────────────
# Spring Boot sends {filename, code} here; we analyse, persist, and return the
# full result (including the new MongoDB _id so Spring Boot can reference it).

@router.post(
    "/",
    response_model=AnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyse a file (called by Spring Boot)",
)
async def create_analysis(payload: AnalysisRequest) -> AnalysisResponse:
    db = get_database()

    # Run the three analysers
    result = run_full_analysis(payload.code)

    # Build and insert the MongoDB document
    doc = build_document(
        filename=payload.filename,
        score=result["score"],
        complexity=result["complexity"],
        style_issues=result["style_issues"],
        duplication_pct=result["duplication_pct"],
    )
    insert_result = await db[COLLECTION].insert_one(doc)

    # Fetch the saved document so we can return the _id
    saved = await db[COLLECTION].find_one({"_id": insert_result.inserted_id})
    if saved is None:
        raise HTTPException(status_code=500, detail="Failed to retrieve saved analysis.")

    return document_to_response(saved)


# ── GET /analyses ──────────────────────────────────────────────────────────────
# Returns all stored analyses sorted by newest-first.
# Spring Boot can use this to build a history view.

@router.get(
    "/",
    response_model=List[AnalysisResponse],
    summary="Get all stored analyses (newest first)",
)
async def get_all_analyses() -> List[AnalysisResponse]:
    db = get_database()
    cursor = db[COLLECTION].find().sort("analyzed_at", -1)
    docs = await cursor.to_list(length=100)
    return [document_to_response(doc) for doc in docs]


# ── GET /analyses/latest ───────────────────────────────────────────────────────
# Returns the single most-recent analysis.
# The frontend dashboard calls this endpoint on load.

@router.get(
    "/latest",
    response_model=AnalysisResponse,
    summary="Get the most recent analysis",
)
async def get_latest_analysis() -> AnalysisResponse:
    db = get_database()
    doc = await db[COLLECTION].find_one(sort=[("analyzed_at", -1)])
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No analyses found. POST to /analyses first.",
        )
    return document_to_response(doc)


# ── GET /analyses/{id} ─────────────────────────────────────────────────────────
# Spring Boot passes the _id string it received from POST; we look it up.

@router.get(
    "/{analysis_id}",
    response_model=AnalysisResponse,
    summary="Get a specific analysis by MongoDB _id",
)
async def get_analysis_by_id(analysis_id: str) -> AnalysisResponse:
    db = get_database()

    try:
        oid = ObjectId(analysis_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'{analysis_id}' is not a valid MongoDB ObjectId.",
        )

    doc = await db[COLLECTION].find_one({"_id": oid})
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No analysis found with id '{analysis_id}'.",
        )

    return document_to_response(doc)
