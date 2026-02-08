"""Database setup and models using SQLAlchemy."""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import Column, String, Text, DateTime, Enum, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

Base = declarative_base()


class JobStatus(str, PyEnum):
    """Enum for job status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class Job(Base):
    """Job model for tracking call orchestration jobs."""
    __tablename__ = "jobs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    status = Column(Enum(JobStatus), default=JobStatus.PENDING, nullable=False)

    # JSON fields stored as text
    intake_request = Column(Text, nullable=False)  # JSON: phone_numbers + user_request
    parsed_context = Column(Text, nullable=True)   # JSON: Claude's parsing
    call_ids = Column(Text, nullable=True)         # JSON: list of Cartesia call IDs
    call_transcripts = Column(Text, nullable=True) # JSON: collected transcripts
    summary = Column(Text, nullable=True)          # Final Claude summary

    # Error handling
    error_message = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


# Database engine and session
engine = None
SessionLocal = None


def init_db(database_url: str = "sqlite:///./call_me_maybe.db"):
    """Initialize database connection and create tables."""
    global engine, SessionLocal

    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {}
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # Create all tables
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    """Dependency for getting database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
