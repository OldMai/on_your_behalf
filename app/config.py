"""Configuration management for the application."""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration."""

    # Cartesia API
    CARTESIA_API_KEY: str = os.getenv("CARTESIA_API_KEY", "")
    CARTESIA_AGENT_ID: str = os.getenv("CARTESIA_AGENT_ID", "")

    # Anthropic API
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

    # Server Configuration
    PORT: int = int(os.getenv("PORT", "8000"))
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./call_me_maybe.db")

    @classmethod
    def validate(cls) -> None:
        """Validate that all required configuration is present."""
        errors = []

        if not cls.CARTESIA_API_KEY:
            errors.append("CARTESIA_API_KEY is not set")

        if not cls.CARTESIA_AGENT_ID:
            errors.append("CARTESIA_AGENT_ID is not set")

        if not cls.ANTHROPIC_API_KEY:
            errors.append("ANTHROPIC_API_KEY is not set")

        if errors:
            raise ValueError(
                f"Missing required configuration:\n" + "\n".join(f"  - {e}" for e in errors)
            )


# Global config instance
config = Config()
