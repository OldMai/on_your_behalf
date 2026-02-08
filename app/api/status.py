"""API endpoint for checking job status."""

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas import StatusResponse
from app.database import get_db, Job

router = APIRouter()


@router.get("/status/{job_id}", response_model=StatusResponse)
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    Get the current status of a job.

    Args:
        job_id: The unique job identifier
        db: Database session

    Returns:
        StatusResponse with job status and progress information
    """
    # Query job from database
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    # Parse intake request to get total calls
    intake_request = json.loads(job.intake_request)
    total_calls = len(intake_request.get("phone_numbers", []))

    # Parse call_ids to count completed calls
    calls_completed = 0
    if job.call_ids:
        try:
            call_ids_data = json.loads(job.call_ids)
            # Count calls with terminal status
            calls_completed = sum(
                1 for call in call_ids_data
                if call.get("status") in ["completed", "failed", "no-answer", "busy"]
            )
        except json.JSONDecodeError:
            pass

    # Generate progress message
    if job.status.value == "pending":
        progress = "Job is queued and will start processing soon"
    elif job.status.value == "in_progress":
        progress = f"Making calls: {calls_completed}/{total_calls} completed"
    elif job.status.value == "completed":
        progress = "All calls completed and summary generated"
    elif job.status.value == "failed":
        progress = f"Job failed: {job.error_message or 'Unknown error'}"
    else:
        progress = "Unknown status"

    return StatusResponse(
        job_id=job.id,
        status=job.status.value,
        progress=progress,
        calls_completed=calls_completed,
        total_calls=total_calls
    )
