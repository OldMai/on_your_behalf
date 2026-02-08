# Quick Start Guide

Get Call Me Maybe running in 5 minutes!

## Prerequisites

- Python 3.8+
- Cartesia API account
- Anthropic API account

## Steps

### 1. Install Dependencies

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Set Up Environment Variables

```bash
# Copy example file
cp .env.example .env

# Edit .env with your API keys
nano .env  # or use your favorite editor
```

Add your keys:
```
CARTESIA_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
CARTESIA_AGENT_ID=will_add_after_deployment
```

### 3. Deploy Voice Agent

```bash
cd agent
pip install -r requirements.txt
cartesia auth login
cartesia init
# Follow prompts to deploy
# Copy the agent_id back to .env
cd ..
```

### 4. Start Server

```bash
# Initialize database
python -c "from app.database import init_db; init_db()"

# Start server
uvicorn app.main:app --reload --port 8000
```

### 5. Test It!

```bash
# Submit a job
curl -X POST http://localhost:8000/intake \
  -H "Content-Type: application/json" \
  -d '{
    "phone_numbers": ["+1234567890"],
    "user_request": "Ask about their availability for a meeting"
  }'

# Check status (use job_id from response)
curl http://localhost:8000/status/{job_id}

# Get result (when completed)
curl http://localhost:8000/result/{job_id}
```

## Troubleshooting

**Server won't start?**
- Check all API keys are set in `.env`
- Make sure virtual environment is activated
- Verify AGENT_ID is set after deploying agent

**Calls not working?**
- Phone numbers must be in E.164 format (+1234567890)
- Verify Cartesia agent is deployed and running
- Check API keys are valid

**Need help?**
- Visit http://localhost:8000/docs for interactive API docs
- Check README.md for full documentation
- Review server logs for error details

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Explore the interactive API docs at http://localhost:8000/docs
- Customize the voice agent in `agent/main.py`
- Add your own features!
