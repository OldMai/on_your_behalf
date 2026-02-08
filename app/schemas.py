"""Pydantic models for API request/response validation."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
import re


class IntakeRequest(BaseModel):
    """Request model for intake endpoint."""
    phone_numbers: List[str] = Field(..., min_length=1, description="List of phone numbers to call")
    user_request: str = Field(..., min_length=1, description="Description of what to ask during calls")
    business_names: Optional[Dict[str, str]] = Field(None, description="Optional mapping of phone numbers to business names")

    @field_validator("phone_numbers")
    @classmethod
    def validate_phone_numbers(cls, v: List[str]) -> List[str]:
        """Validate phone number format."""
        phone_pattern = re.compile(r'^\+?[1-9]\d{1,14}$')  # E.164 format
        for phone in v:
            # Remove common formatting characters
            clean_phone = re.sub(r'[\s\-\(\)]', '', phone)
            if not phone_pattern.match(clean_phone):
                raise ValueError(f"Invalid phone number format: {phone}. Use E.164 format (e.g., +1234567890)")
        return v


class IntakeResponse(BaseModel):
    """Response model for intake endpoint."""
    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Current job status")
    message: str = Field(..., description="Human-readable message")


class StatusResponse(BaseModel):
    """Response model for status endpoint."""
    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Current job status")
    progress: str = Field(..., description="Human-readable progress message")
    calls_completed: int = Field(..., description="Number of calls completed")
    total_calls: int = Field(..., description="Total number of calls")


class CallDetail(BaseModel):
    """Details of a single call."""
    phone_number: str
    status: str
    duration: Optional[str] = None
    transcript: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None


class ResultResponse(BaseModel):
    """Response model for result endpoint."""
    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Current job status")
    summary: Optional[str] = Field(None, description="AI-generated summary of all calls")
    call_details: Optional[List[CallDetail]] = Field(None, description="Detailed information about each call")
    error_message: Optional[str] = Field(None, description="Error message if job failed")
