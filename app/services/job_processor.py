"""Background job processor for orchestrating voice calls."""

import asyncio
import json
import time
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app import database
from app.database import Job, JobStatus
from app.services.cartesia_service import get_cartesia_service
from app.services.llm_service import get_llm_service


async def process_job(job_id: str):
    """
    Process a job asynchronously.

    This function:
    1. Loads the job from database
    2. Updates status to "in_progress"
    3. Makes outbound calls to all phone numbers (respecting rate limits)
    4. Polls for call completion
    5. Retrieves call transcripts
    6. Generates summary with Claude
    7. Updates job with results

    Args:
        job_id: The unique job identifier
    """
    db: Session = database.SessionLocal()

    try:
        # Load job
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            print(f"Job {job_id} not found")
            return

        # Update status to in_progress
        job.status = JobStatus.IN_PROGRESS
        db.commit()

        # Parse intake request
        intake_request = json.loads(job.intake_request)
        phone_numbers = intake_request["phone_numbers"]
        user_request = intake_request["user_request"]

        # Parse context for agent
        parsed_context = json.loads(job.parsed_context)

        # Get services
        cartesia_service = get_cartesia_service()
        llm_service = get_llm_service()

        # Get business mapping if available
        business_mapping = parsed_context.get("business_mapping", {})

        # Step 3: Make outbound calls
        call_data = []
        for i, phone_number in enumerate(phone_numbers):
            # Create metadata for agent (per call)
            agent_metadata = {
                "user_context": parsed_context.get("task_description", user_request),
                "key_questions": parsed_context.get("key_questions", []),
                "instructions": parsed_context.get("instructions", ""),
                "conversational_approach": parsed_context.get("conversational_approach", ""),
                "business_name": business_mapping.get(phone_number, ""),
                "business_type": parsed_context.get("business_type", "business")
            }
            try:
                # Respect rate limit: 1 call per second
                if i > 0:
                    await asyncio.sleep(1)

                result = cartesia_service.create_outbound_call(
                    phone_number=phone_number,
                    metadata=agent_metadata
                )

                call_data.append({
                    "call_id": result["call_id"],
                    "phone_number": phone_number,
                    "status": result["status"]
                })

                print(f"Initiated call to {phone_number}: {result['call_id']}")

            except Exception as e:
                print(f"Failed to initiate call to {phone_number}: {str(e)}")
                call_data.append({
                    "call_id": None,
                    "phone_number": phone_number,
                    "status": "failed",
                    "error": str(e)
                })

        # Save call IDs
        job.call_ids = json.dumps(call_data)
        db.commit()

        # Step 4: Poll for call completion
        print(f"Waiting for {len(call_data)} calls to complete...")
        await wait_for_calls_completion(call_data, cartesia_service)

        # Update call statuses
        job.call_ids = json.dumps(call_data)
        db.commit()

        # Step 5: Retrieve call transcripts
        transcripts = []
        for call in call_data:
            call_id = call.get("call_id")
            phone_number = call["phone_number"]

            if call_id and call["status"] not in ["failed"]:
                try:
                    transcript_data = cartesia_service.get_call_transcript(call_id)
                    transcripts.append({
                        "phone_number": phone_number,
                        "status": transcript_data["status"],
                        "duration": transcript_data.get("duration"),
                        "transcript": transcript_data.get("transcript", []),
                        "started_at": transcript_data.get("started_at"),
                        "ended_at": transcript_data.get("ended_at")
                    })
                    print(f"Retrieved transcript for {phone_number}")
                except Exception as e:
                    print(f"Failed to retrieve transcript for {phone_number}: {str(e)}")
                    transcripts.append({
                        "phone_number": phone_number,
                        "status": "failed",
                        "error": str(e)
                    })
            else:
                transcripts.append({
                    "phone_number": phone_number,
                    "status": call.get("status", "failed"),
                    "error": call.get("error", "Call was not initiated")
                })

        # Save transcripts
        job.call_transcripts = json.dumps(transcripts)
        db.commit()

        # Step 6: Generate summary with Claude
        print("Generating summary...")
        summary = llm_service.summarize_call_results(transcripts, user_request)

        # Step 7: Update job as completed
        job.status = JobStatus.COMPLETED
        job.summary = summary
        db.commit()

        print(f"Job {job_id} completed successfully")

    except Exception as e:
        print(f"Job {job_id} failed: {str(e)}")

        # Update job as failed
        job.status = JobStatus.FAILED
        job.error_message = str(e)
        db.commit()

    finally:
        db.close()


async def wait_for_calls_completion(
    call_data: List[Dict[str, Any]],
    cartesia_service,
    poll_interval: int = 5,
    max_wait: int = 300
):
    """
    Wait for all calls to reach terminal status.

    Args:
        call_data: List of call data dicts with call_id and status
        cartesia_service: Cartesia service instance
        poll_interval: Seconds between status checks
        max_wait: Maximum seconds to wait per call
    """
    start_time = time.time()

    while True:
        all_complete = True

        for call in call_data:
            call_id = call.get("call_id")
            current_status = call.get("status")

            # Skip if already terminal or failed to initiate
            if not call_id or current_status in ["completed", "failed", "no-answer", "busy", "cancelled"]:
                continue

            try:
                # Check status
                status = cartesia_service.get_call_status(call_id)
                call["status"] = status

                if status not in ["completed", "failed", "no-answer", "busy", "cancelled"]:
                    all_complete = False

            except Exception as e:
                print(f"Error checking status for call {call_id}: {str(e)}")
                call["status"] = "failed"
                call["error"] = str(e)

        # Check if all calls are complete
        if all_complete:
            print("All calls completed")
            break

        # Check timeout
        elapsed = time.time() - start_time
        if elapsed >= max_wait:
            print(f"Timeout reached ({max_wait}s). Marking remaining calls as timeout.")
            for call in call_data:
                if call.get("status") not in ["completed", "failed", "no-answer", "busy", "cancelled"]:
                    call["status"] = "timeout"
                    call["error"] = "Call did not complete within timeout period"
            break

        # Wait before next poll
        await asyncio.sleep(poll_interval)


# Background task tracking
_background_tasks = set()


async def start_job_processing(job_id: str):
    """
    Start background processing for a job.

    Args:
        job_id: The unique job identifier
    """
    task = asyncio.create_task(process_job(job_id))

    # Track task to prevent garbage collection
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
