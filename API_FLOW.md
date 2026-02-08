# API Flow Diagram

## Complete Request Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT APPLICATION                          │
└────────────┬────────────────────────────────────────────┬───────────┘
             │                                             │
             │ 1. POST /intake                             │
             │ {                                           │
             │   "phone_numbers": ["+123", "+456"],       │
             │   "user_request": "Ask about..."           │
             │ }                                           │
             │                                             │
             ▼                                             │
┌─────────────────────────────────────────────────────────────────────┐
│                      FASTAPI SERVER (app/main.py)                   │
│                                                                     │
│  ┌────────────────────────────────────────────────────────────┐   │
│  │              INTAKE ENDPOINT (app/api/intake.py)           │   │
│  │                                                             │   │
│  │  1. Validate phone numbers ✓                              │   │
│  │  2. Parse with Claude API ──────┐                         │   │
│  │  3. Create Job in DB             │                         │   │
│  │  4. Start background processing  │                         │   │
│  │  5. Return job_id immediately    │                         │   │
│  └──────────────────────────────────┼─────────────────────────┘   │
│                                      │                              │
│                                      ▼                              │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │           ANTHROPIC LLM SERVICE (app/services/llm.py)      │  │
│  │                                                             │  │
│  │  parse_user_request()                                      │  │
│  │  ↓                                                          │  │
│  │  {                                                          │  │
│  │    "task_description": "...",                              │  │
│  │    "key_questions": [...],                                 │  │
│  │    "instructions": "...",                                  │  │
│  │    "conversational_approach": "..."                        │  │
│  │  }                                                          │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │         JOB PROCESSOR (app/services/job_processor.py)      │  │
│  │                    [Background Task]                        │  │
│  │                                                             │  │
│  │  Step 1: Update job status → "in_progress"                │  │
│  │  Step 2: For each phone number:                           │  │
│  │          • Create outbound call ──────┐                    │  │
│  │          • Wait 1 second (rate limit)  │                    │  │
│  │  Step 3: Poll call status             │                    │  │
│  │  Step 4: Retrieve transcripts         │                    │  │
│  │  Step 5: Summarize with Claude ───────┼──┐                │  │
│  │  Step 6: Update job → "completed"     │  │                │  │
│  └────────────────────────────────────────┼──┼────────────────┘  │
│                                            │  │                    │
└────────────────────────────────────────────┼──┼────────────────────┘
                                             │  │
                                             │  │
           ┌─────────────────────────────────┘  │
           │                                     │
           ▼                                     │
┌─────────────────────────────────────────┐     │
│   CARTESIA API (cartesia_service.py)    │     │
│                                          │     │
│  create_outbound_call()                 │     │
│  ↓                                       │     │
│  {                                       │     │
│    "call_id": "xyz",                    │     │
│    "status": "active"                   │     │
│  }                                       │     │
│                                          │     │
│  get_call_status() [poll every 5s]     │     │
│  ↓                                       │     │
│  "active" → "completed"                 │     │
│                                          │     │
│  get_call_transcript()                  │     │
│  ↓                                       │     │
│  {                                       │     │
│    "transcript": [                      │     │
│      {"role": "agent", "text": "..."},  │     │
│      {"role": "user", "text": "..."}   │     │
│    ]                                     │     │
│  }                                       │     │
└─────────────────────────────────────────┘     │
           │                                     │
           │                                     │
           ▼                                     │
┌─────────────────────────────────────────┐     │
│  VOICE AGENT (agent/main.py)           │     │
│                                          │     │
│  • Receives metadata with context       │     │
│  • Uses Claude Haiku for conversation   │     │
│  • Natural information gathering        │     │
│  • Ends call when done                  │     │
└─────────────────────────────────────────┘     │
                                                 │
           ┌─────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│   ANTHROPIC LLM SERVICE                 │
│                                          │
│  summarize_call_results()               │
│  ↓                                       │
│  "I called 2 people...                  │
│   1. +123: Available                    │
│   2. +456: Not available                │
│   Recommendation: ..."                  │
└─────────────────────────────────────────┘
           │
           ▼
      [Stored in DB]
           │
           │
┌──────────┴──────────┐
│                     │
│ 2. GET /status/{id} │  Client polls for status
│ ↓                   │
│ {                   │
│   "status":         │
│   "in_progress",    │
│   "progress": "1/2" │
│ }                   │
│                     │
│ 3. GET /result/{id} │  When completed
│ ↓                   │
│ {                   │
│   "status":         │
│   "completed",      │
│   "summary": "...", │
│   "call_details": []│
│ }                   │
└─────────────────────┘
```

## Job State Transitions

```
┌─────────┐
│ PENDING │  Job created, queued for processing
└────┬────┘
     │
     │ Background processor picks up job
     ▼
┌─────────────┐
│ IN_PROGRESS │  Making calls, polling status
└─────┬───────┘
      │
      ├───────── Success ──────▶ ┌───────────┐
      │                          │ COMPLETED │
      │                          └───────────┘
      │
      └───────── Error ────────▶ ┌────────┐
                                 │ FAILED │
                                 └────────┘
```

## Database Schema

```
┌──────────────────────────────────────────┐
│              jobs table                  │
├──────────────────────────────────────────┤
│ id                 VARCHAR (UUID)  PK    │
│ status             ENUM                  │
│ intake_request     TEXT (JSON)           │
│ parsed_context     TEXT (JSON)           │
│ call_ids           TEXT (JSON)           │
│ call_transcripts   TEXT (JSON)           │
│ summary            TEXT                  │
│ error_message      TEXT                  │
│ created_at         DATETIME              │
│ updated_at         DATETIME              │
└──────────────────────────────────────────┘
```

## Timing Flow

```
Time  Action
─────────────────────────────────────────────────────────────
t=0s    Client submits POST /intake
        ↓
t=0.5s  Claude parses request
        Job created with status="pending"
        Response returned with job_id
        Background task starts
        ↓
t=1s    Background: Make call to number 1
        ↓
t=2s    Background: Make call to number 2 (1s rate limit)
        ↓
t=3-30s Background: Calls in progress
        Client: Polls GET /status every 5s
        ↓
t=30s   Both calls complete
        Background: Retrieve transcripts
        ↓
t=32s   Claude generates summary
        Job status → "completed"
        ↓
t=35s   Client: GET /result returns final summary
```

## Error Handling Points

```
┌─────────────────┐
│ Intake Endpoint │
└────────┬────────┘
         │
         ├─ Invalid phone format → 400 Bad Request
         ├─ Missing fields → 400 Bad Request
         ├─ Claude API error → 500 Internal Error
         └─ Database error → 500 Internal Error

┌──────────────────┐
│ Job Processor    │
└────────┬─────────┘
         │
         ├─ Call creation fails → Mark call as failed, continue
         ├─ Call timeout → Mark as timeout, continue
         ├─ Transcript error → Mark as failed, continue
         ├─ Summary error → Job status → "failed"
         └─ Database error → Job status → "failed"

┌──────────────────┐
│ Result Endpoint  │
└────────┬─────────┘
         │
         ├─ Job not found → 404 Not Found
         ├─ Job not completed → 400 Bad Request
         └─ Success → 200 OK with summary
```
