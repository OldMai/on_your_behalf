"""API endpoint for retrieving job results."""

import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas import ResultResponse, CallDetail
from app.database import get_db, Job

router = APIRouter()


@router.get("/result/{job_id}", response_model=ResultResponse)
async def get_job_result(job_id: str, db: Session = Depends(get_db)):
    """
    Get the final result of a completed job.

    This endpoint only returns results for jobs with status "completed".
    For jobs still in progress, use the /status endpoint.

    Args:
        job_id: The unique job identifier
        db: Database session

    Returns:
        ResultResponse with summary and call details
    """
    # Query job from database
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    # Check if job is completed
    if job.status.value == "failed":
        return ResultResponse(
            job_id=job.id,
            status=job.status.value,
            summary=None,
            call_details=None,
            error_message=job.error_message
        )

    if job.status.value != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Job is not yet completed. Current status: {job.status.value}. Use /status/{job_id} to check progress."
        )

    # Parse call transcripts for call details
    call_details: List[CallDetail] = []
    if job.call_transcripts:
        try:
            transcripts_data = json.loads(job.call_transcripts)
            for call in transcripts_data:
                call_details.append(CallDetail(
                    phone_number=call.get("phone_number", "Unknown"),
                    status=call.get("status", "unknown"),
                    duration=call.get("duration"),
                    transcript=call.get("transcript"),
                    error=call.get("error")
                ))
        except json.JSONDecodeError:
            pass

    return ResultResponse(
        job_id=job.id,
        status=job.status.value,
        summary=job.summary,
        call_details=call_details,
        error_message=job.error_message
    )
