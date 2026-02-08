# Call Me Maybe

Backend server for orchestrating multiple outbound voice agent calls to gather information and provide summarized responses.

## Overview

This project builds a system that:
- Accepts intake requests with phone numbers and user request descriptions
- Uses Anthropic's Claude API to parse and understand user requests
- Makes outbound calls to each number using Cartesia voice agents
- Passes user context to agents for open-ended natural conversations
- Tracks call completion and gathers transcripts
- Uses Claude API to generate comprehensive summaries
- Returns results via asynchronous job-based API

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ POST /intake
       ▼
┌─────────────────────────────────────────┐
│         FastAPI Backend Server          │
│  ┌───────────────────────────────────┐  │
│  │  1. Parse request with Claude API │  │
│  │  2. Create job (pending status)   │  │
│  │  3. Return job_id                 │  │
│  └───────────────────────────────────┘  │
│  ┌───────────────────────────────────┐  │
│  │    Background Job Processor       │  │
│  │  - Make outbound calls (Cartesia) │  │
│  │  - Poll call status               │  │
│  │  - Retrieve transcripts           │  │
│  │  - Summarize with Claude          │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
       ▲
       │ GET /status/{job_id}
       │ GET /result/{job_id}
       ▼
┌─────────────┐
│   Client    │
└─────────────┘
```

## Technology Stack

- **Backend Framework**: FastAPI (Python)
- **LLM**: Anthropic Claude API
- **Voice Calls**: Cartesia API
- **Database**: SQLite (upgradeable to PostgreSQL/MySQL)
- **Dependencies**: See `requirements.txt`

## Setup Instructions

### 1. Clone and Install Dependencies

```bash
# Navigate to project directory
cd call_me_maybe

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install backend dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your API keys
```

Required environment variables:

```bash
# Cartesia API
CARTESIA_API_KEY=your_cartesia_api_key_here
CARTESIA_AGENT_ID=your_deployed_agent_id_here

# Anthropic API
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Server Configuration
PORT=8000
DATABASE_URL=sqlite:///./call_me_maybe.db
```

### 3. Deploy Cartesia Voice Agent

```bash
# Navigate to agent directory
cd agent

# Install agent dependencies
pip install -r requirements.txt

# Login to Cartesia
cartesia auth login

# Initialize and deploy agent
cartesia init

# Follow prompts to link agent
# Copy the agent_id and add to .env as CARTESIA_AGENT_ID
```

### 4. Initialize Database

```bash
# Return to project root
cd ..

# Initialize database (creates tables)
python -c "from app.database import init_db; init_db()"
```

### 5. Start the Server

```bash
# Start FastAPI server
uvicorn app.main:app --reload --port 8000

# Server will be available at http://localhost:8000
# API documentation at http://localhost:8000/docs
```

## API Documentation

### POST /intake

Submit a new call orchestration job.

**Request Body:**
```json
{
  "phone_numbers": ["+1234567890", "+0987654321"],
  "user_request": "Call these numbers and ask about their availability for a meeting next Tuesday at 2pm. Find out if they prefer virtual or in-person."
}
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Job created successfully. Use /status/{job_id} to check progress."
}
```

**Status Codes:**
- `200`: Job created successfully
- `400`: Invalid request (bad phone numbers or missing fields)
- `500`: Server error

---

### GET /status/{job_id}

Check the status of a job.

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "in_progress",
  "progress": "Making calls: 1/2 completed",
  "calls_completed": 1,
  "total_calls": 2
}
```

**Status Values:**
- `pending`: Job is queued
- `in_progress`: Calls are being made
- `completed`: All calls completed and summary generated
- `failed`: Job failed (check error_message in /result)

**Status Codes:**
- `200`: Success
- `404`: Job not found

---

### GET /result/{job_id}

Get the final summary (only available when status is "completed").

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "summary": "I called 2 people about meeting availability for Tuesday at 2pm:\n\n1. +1234567890: Available, prefers virtual meeting\n2. +0987654321: Not available Tuesday, suggests Wednesday instead\n\nRecommendation: Schedule virtual meeting on Wednesday at 2pm to accommodate both participants.",
  "call_details": [
    {
      "phone_number": "+1234567890",
      "status": "completed",
      "duration": "45 seconds",
      "transcript": [
        {"role": "agent", "text": "Hi! I'm calling to chat with you briefly about something. Do you have a moment to talk?"},
        {"role": "user", "text": "Sure, what's this about?"},
        ...
      ]
    }
  ]
}
```

**Status Codes:**
- `200`: Success
- `400`: Job not yet completed
- `404`: Job not found

---

### Additional Endpoints

**GET /**
- Root endpoint with API information

**GET /health**
- Health check endpoint

**GET /docs**
- Interactive API documentation (Swagger UI)

## Usage Example

```bash
# 1. Submit intake request
curl -X POST http://localhost:8000/intake \
  -H "Content-Type: application/json" \
  -d '{
    "phone_numbers": ["+1234567890"],
    "user_request": "Ask about their favorite color and why they like it"
  }'

# Response: {"job_id": "abc-123", "status": "pending", ...}

# 2. Check status
curl http://localhost:8000/status/abc-123

# 3. Get result (after completion)
curl http://localhost:8000/result/abc-123
```

## Project Structure

```
call_me_maybe/
├── .env                       # API keys (not committed)
├── .env.example              # Example env file
├── .gitignore                # Ignore sensitive files
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Configuration management
│   ├── database.py          # Database setup and models
│   ├── schemas.py           # Pydantic models for API
│   ├── api/
│   │   ├── __init__.py
│   │   ├── intake.py        # POST /intake endpoint
│   │   ├── status.py        # GET /status/{job_id}
│   │   └── result.py        # GET /result/{job_id}
│   ├── services/
│   │   ├── __init__.py
│   │   ├── llm_service.py   # Anthropic API integration
│   │   ├── cartesia_service.py  # Cartesia API integration
│   │   └── job_processor.py     # Background job processing
│   └── models/
│       ├── __init__.py
│       └── job.py           # Job model (defined in database.py)
└── agent/
    ├── main.py              # Cartesia voice agent code
    └── requirements.txt     # Agent dependencies
```

## Error Handling

The system handles various error scenarios:

1. **Invalid phone numbers**: Validated at intake using E.164 format
2. **API failures**: Logged and marked in job status
3. **Failed calls**: Individual calls can fail without affecting others
4. **Timeout**: Maximum 5 minutes per call
5. **Rate limiting**: Respects Cartesia's 1 call/second limit

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest
```

### Database Management

```bash
# Initialize/reset database
python -c "from app.database import init_db; init_db()"

# View database
sqlite3 call_me_maybe.db
```

### Viewing Logs

The application logs to stdout. View logs when running with:

```bash
uvicorn app.main:app --reload --port 8000 --log-level info
```

## Production Deployment

For production deployment:

1. **Use PostgreSQL**: Change `DATABASE_URL` to PostgreSQL connection string
2. **Add Authentication**: Implement API key authentication for /intake
3. **Configure CORS**: Restrict `allow_origins` in `app/main.py`
4. **Use Job Queue**: Replace in-memory background tasks with Redis/Celery
5. **Add Monitoring**: Integrate Sentry, CloudWatch, or similar
6. **Rate Limiting**: Add rate limiting middleware
7. **HTTPS**: Deploy behind reverse proxy (nginx) with SSL
8. **Environment**: Use proper environment variable management (AWS Secrets Manager, etc.)

## Troubleshooting

### Configuration Errors

If you see configuration validation errors on startup:
```
✗ Configuration error: Missing required configuration:
  - CARTESIA_API_KEY is not set
```

Make sure your `.env` file exists and contains all required variables.

### Database Errors

If you encounter database errors:
```bash
# Delete and reinitialize database
rm call_me_maybe.db
python -c "from app.database import init_db; init_db()"
```

### Call Failures

If calls consistently fail:
1. Verify Cartesia agent is deployed and AGENT_ID is correct
2. Check phone number format (must be E.164: +1234567890)
3. Check Cartesia API key is valid
4. Review logs for specific error messages

## License

MIT

## Support

For issues or questions:
1. Check the API documentation at `/docs`
2. Review error messages in the response
3. Check server logs for detailed error information
