# Setup Guide

This guide walks you through setting up the HubSpot Lead Intake Agent from scratch.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Running the Service](#running-the-service)
5. [Testing](#testing)
6. [HubSpot Integration Setup](#hubspot-integration-setup)
7. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required

- **Python 3.11 or higher**
  ```bash
  python --version  # Should show 3.11.x or higher
  ```

- **Anthropic API Key**
  - Sign up at [console.anthropic.com](https://console.anthropic.com/)
  - Create a new API key
  - Note: You'll need credits on your account (Claude API is pay-as-you-go)

### Optional (for full HubSpot integration)

- **HubSpot Account** (Free tier works)
  - Sign up at [hubspot.com](https://www.hubspot.com/)
  - Access to portal settings (to create private app)

## Installation

### Step 1: Clone/Download the Project

```bash
cd hubspot-lead-agent
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# You should see (venv) in your terminal prompt
```

### Step 3: Install Dependencies

```bash
# Install all required packages
pip install -r requirements.txt

# Or using poetry if you prefer
# poetry install
```

This will install:
- FastAPI (web framework)
- Anthropic SDK (Claude API)
- FAISS (vector search)
- Sentence Transformers (embeddings)
- Structlog (logging)
- And all other dependencies

### Step 4: Verify Installation

```bash
python -c "import fastapi, anthropic, faiss; print('All packages installed successfully!')"
```

If you see "All packages installed successfully!", you're good to go!

## Configuration

### Step 1: Create Environment File

```bash
# Copy the example environment file
cp .env.example .env
```

### Step 2: Edit .env File

Open `.env` in your text editor and configure:

```bash
# REQUIRED: Add your Claude API key
ANTHROPIC_API_KEY=sk-ant-api03-YOUR_KEY_HERE

# OPTIONAL: HubSpot (can leave as-is for testing with mock mode)
HUBSPOT_ACCESS_TOKEN=your_token_here
HUBSPOT_MOCK_MODE=true  # Set to false when ready for real integration

# OPTIONAL: Other settings (defaults are fine)
LOG_LEVEL=INFO
ENVIRONMENT=development
API_HOST=0.0.0.0
API_PORT=8000
```

**Getting your Claude API Key**:
1. Go to [console.anthropic.com](https://console.anthropic.com/)
2. Sign in or create account
3. Navigate to API Keys section
4. Click "Create Key"
5. Copy the key (starts with `sk-ant-`)
6. Paste into `.env` file

### Step 3: Verify Configuration

```bash
# Test that environment loads correctly
python -c "from src.core.config import settings; print(f'Config loaded: {settings.environment}')"
```

You should see: `Config loaded: development`

## Running the Service

### Development Mode (Recommended for Testing)

```bash
# From the project root
python src/main.py
```

You should see output like:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

The service is now running! Keep this terminal open.

### Alternative: Using Uvicorn Directly

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

The `--reload` flag auto-restarts the server when you change code (useful for development).

### Verify Service is Running

Open another terminal and test:

```bash
# Health check
curl http://localhost:8000/api/v1/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "hubspot-lead-agent",
  "version": "0.1.0"
}
```

## Testing

### Step 1: Access API Documentation

Open your browser and go to:
- **Interactive API Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

The `/docs` page lets you test endpoints directly in your browser!

### Step 2: Test with a Simple Lead

Create a file `test_lead.json`:

```json
{
  "name": "Test User",
  "email": "test@example.com",
  "company": "Test Company",
  "message": "We are interested in HubSpot implementation and CRM migration. We have a budget of $50k and need this done within 3 months.",
  "phone": "+1-555-0100"
}
```

Send the request:

```bash
curl -X POST "http://localhost:8000/api/v1/intake" \
  -H "Content-Type: application/json" \
  -d @test_lead.json
```

You should get a response with:
- `lead_analysis` object with intent, score, summary, etc.
- `hubspot_contact_id` (will be mock ID since we're in mock mode)
- `processing_time_ms` (typically 2-5 seconds)
- `status: "success"`

### Step 3: Check the Logs

In the terminal where the service is running, you'll see structured logs showing:
- Request started
- RAG retrieval completed
- Lead analysis completed
- Intent classified
- HubSpot operations (mock mode)
- Request completed with timing

### Step 4: Test Different Scenarios

Try the example payloads from `docs/example_payloads.md`:
- High-value enterprise lead
- Support request
- Partnership inquiry
- Low-quality lead

Each should produce different scores, intents, and follow-up emails.

## HubSpot Integration Setup

### Step 1: Create HubSpot Private App

1. Log in to your HubSpot account
2. Go to **Settings** (gear icon) → **Integrations** → **Private Apps**
3. Click **"Create a private app"**
4. Fill in details:
   - **Name**: "Lead Intake Agent"
   - **Description**: "AI-powered lead processing automation"

### Step 2: Configure Scopes

Under the **Scopes** tab, enable:

**CRM Scopes**:
- ✅ `crm.objects.contacts.read`
- ✅ `crm.objects.contacts.write`
- ✅ `crm.objects.deals.read`
- ✅ `crm.objects.deals.write`

**Engagement Scopes**:
- ✅ `crm.objects.notes.write`
- ✅ `crm.objects.tasks.write`

### Step 3: Create App and Copy Token

1. Click **"Create app"**
2. Click **"Show token"** and copy the access token
3. It will look like: `pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`

### Step 4: Update .env File

```bash
HUBSPOT_ACCESS_TOKEN=pat-na1-YOUR_TOKEN_HERE
HUBSPOT_MOCK_MODE=false  # Important: disable mock mode
```

### Step 5: Restart the Service

Stop the server (Ctrl+C) and start it again:

```bash
python src/main.py
```

### Step 6: Test Real HubSpot Integration

Send a test lead:

```bash
curl -X POST "http://localhost:8000/api/v1/intake" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Real Test User",
    "email": "realtest@example.com",
    "company": "Real Test Co",
    "message": "Testing HubSpot integration with a sales inquiry about CRM implementation.",
    "phone": "+1-555-9999"
  }'
```

### Step 7: Verify in HubSpot

1. Go to **Contacts** in HubSpot
2. Search for "realtest@example.com"
3. You should see:
   - Contact with all fields populated
   - Timeline note with AI analysis
   - Follow-up task created
   - (Maybe) A deal if the lead scored high enough

## Troubleshooting

### "ModuleNotFoundError: No module named 'X'"

**Solution**: Install dependencies again
```bash
pip install -r requirements.txt
```

### "ANTHROPIC_API_KEY not found" or Similar Environment Variable Errors

**Solution**:
1. Verify `.env` file exists in project root
2. Check that it contains the variable
3. Restart the service to pick up changes
4. Try loading explicitly:
   ```bash
   source .env  # On macOS/Linux
   set -a; source .env; set +a  # Alternative
   ```

### "Port 8000 already in use"

**Solution**: Either kill the existing process or use a different port
```bash
# Use different port
python src/main.py --port 8001
# Or:
uvicorn src.main:app --port 8001
```

### Slow Response Times (>10 seconds)

**Possible causes**:
1. First request builds the vector index (expected, 5-10 seconds)
2. Slow Claude API response (check your internet connection)
3. Check logs for where time is spent

**Solution**: Subsequent requests should be faster (2-5 seconds)

### HubSpot Integration Errors

**Error: "Invalid access token"**
- Verify token is correct in `.env`
- Check that private app is still active in HubSpot
- Ensure all required scopes are enabled

**Error: "Property X doesn't exist"**
- The integration tries to write custom properties
- Either create them in HubSpot or modify `src/integrations/hubspot.py` to use only standard fields

**Error: "Rate limit exceeded"**
- HubSpot has rate limits (100 requests/10 seconds)
- The client has retry logic, should handle automatically
- For high volume, consider adding delays between requests

### Vector Index Issues

**Error: "Service offerings file not found"**
- Verify `data/service_offerings.json` exists
- Check file path in error message

**Solution**: The file should be included in the project. If missing, check that you have all project files.

**Error: FAISS index errors**
- Delete the vector store and let it rebuild:
  ```bash
  rm -rf data/vector_store/
  # Restart service - it will rebuild automatically
  ```

## Next Steps

Once you have the service running:

1. **Review the Architecture**: Read the main README.md to understand the workflow
2. **Customize Prompts**: Edit `src/llm/prompts.py` to match your use case
3. **Add Services**: Update `data/service_offerings.json` with your actual offerings
4. **Test Different Scenarios**: Use example payloads from `docs/example_payloads.md`
5. **Monitor Logs**: Watch the structured logs to understand system behavior
6. **Set Up Webhooks**: Configure HubSpot to send leads automatically (see README)

## Getting Help

If you encounter issues not covered here:

1. Check the main README.md troubleshooting section
2. Review the logs for specific error messages
3. Test each component individually:
   - Environment: `python -c "from src.core.config import settings; print(settings)"`
   - Claude API: Test with a simple Anthropic SDK script
   - HubSpot API: Test with curl to their API directly

## Production Deployment

For deploying to production:

1. Set `ENVIRONMENT=production` in `.env`
2. Change `LOG_LEVEL=WARNING` or `ERROR`
3. Use a production WSGI server (already using Uvicorn, which is production-ready)
4. Set up proper secrets management (don't commit `.env` file)
5. Configure monitoring and alerting
6. Enable CORS restrictions in `src/main.py`
7. Add authentication to endpoints

See the main README for deployment examples (Docker, etc.).
