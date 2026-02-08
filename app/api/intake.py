"""API endpoint for submitting intake requests."""

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas import IntakeRequest, IntakeResponse
from app.database import get_db, Job, JobStatus
from app.services.llm_service import get_llm_service
from app.services.job_processor import start_job_processing

router = APIRouter()


@router.post("/intake", response_model=IntakeResponse)
async def submit_intake(request: IntakeRequest, db: Session = Depends(get_db)):
    """
    Submit a new call orchestration job.

    This endpoint:
    1. Validates the phone numbers and request
    2. Uses Claude API to parse the user request into structured context
    3. Creates a job in the database with "pending" status
    4. Triggers background processing
    5. Returns the job_id immediately

    Args:
        request: IntakeRequest with phone_numbers and user_request
        db: Database session

    Returns:
        IntakeResponse with job_id, status, and message
    """
    try:
        # Get LLM service
        llm_service = get_llm_service()

        # Parse user request with Claude
        parsed_context = llm_service.parse_user_request(
            user_request=request.user_request,
            phone_numbers=request.phone_numbers,
            business_names=request.business_names
        )

        # Create job in database
        job = Job(
            status=JobStatus.PENDING,
            intake_request=json.dumps({
                "phone_numbers": request.phone_numbers,
                "user_request": request.user_request
            }),
            parsed_context=json.dumps(parsed_context)
        )

        db.add(job)
        db.commit()
        db.refresh(job)

        # Start background processing
        await start_job_processing(job.id)

        return IntakeResponse(
            job_id=job.id,
            status=job.status.value,
            message=f"Job created successfully. Use /status/{job.id} to check progress."
        )

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create job: {str(e)}")
