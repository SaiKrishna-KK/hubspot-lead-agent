# Quick Start Guide - HubSpot Lead Intake Agent

Get the service running in under 5 minutes.

## Prerequisites

- Python 3.11+
- Claude API key ([get one here](https://console.anthropic.com/))

## Installation (30 seconds)

```bash
cd hubspot-lead-agent

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.example .env
```

## Configuration (1 minute)

Edit `.env` and add your API key:

```bash
ANTHROPIC_API_KEY=sk-ant-your-key-here
HUBSPOT_MOCK_MODE=true  # Use mock mode for testing
```

## Run (10 seconds)

```bash
# Option 1: Using the startup script (Recommended)
./START_HERE.sh

# Option 2: Direct Python with PYTHONPATH
PYTHONPATH=. python src/main.py

# Option 3: Using Make
make run
```

Service starts at: http://localhost:8000

## Test (30 seconds)

### Browser Test
1. Open http://localhost:8000/docs
2. Expand `POST /api/v1/intake`
3. Click "Try it out"
4. Use this example:

```json
{
  "name": "Test User",
  "email": "test@example.com",
  "company": "Test Corp",
  "message": "We need HubSpot implementation. Budget is $50k, timeline is 2 months.",
  "phone": "+1-555-0100"
}
```

5. Click "Execute"
6. See results in 2-5 seconds!

### Command Line Test

```bash
curl -X POST "http://localhost:8000/api/v1/intake" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "email": "test@example.com",
    "company": "Test Corp",
    "message": "We need HubSpot implementation. Budget is $50k, timeline is 2 months."
  }'
```

## What You'll Get Back

```json
{
  "request_id": "...",
  "lead_analysis": {
    "intent": "sales",
    "lead_score": 87,
    "summary": "Test Corp is a qualified lead seeking HubSpot implementation...",
    "next_steps": [
      "Schedule discovery call within 24 hours",
      "Send implementation case study",
      "Prepare scoping document"
    ],
    "follow_up_email": "Hi Test User,\n\nThank you for reaching out..."
  },
  "hubspot_contact_id": "mock-contact-abc123",
  "processing_time_ms": 3245.6,
  "status": "success"
}
```

## Common Commands

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Run demo lead
make demo

# Rebuild vector index (after editing service_offerings.json)
make rebuild-index

# Clean up
make clean
```

## Next Steps

1. **Read the full README**: Comprehensive guide in `README.md`
2. **Try different scenarios**: Examples in `docs/example_payloads.md`
3. **Set up HubSpot**: Guide in `docs/SETUP_GUIDE.md`
4. **Understand the system**: Architecture in `docs/ARCHITECTURE.md`

## Troubleshooting

**Error: "ANTHROPIC_API_KEY not found"**
→ Edit `.env` and add your API key

**Error: Port already in use**
→ Change port: `uvicorn src.main:app --port 8001`

**First request slow (~10 seconds)**
→ Normal! Building vector index. Subsequent requests are fast.

**Want real HubSpot integration?**
→ See `docs/SETUP_GUIDE.md` section "HubSpot Integration Setup"

## Files Overview

```
hubspot-lead-agent/
├── README.md              # ← Start here
├── QUICKSTART.md          # ← You are here
├── docs/
│   ├── SETUP_GUIDE.md     # Detailed setup
│   ├── ARCHITECTURE.md    # System design
│   └── example_payloads.md # Test cases
├── src/                   # Source code
├── data/                  # Service offerings (RAG)
└── .env                   # Your config
```

## Support

- API Docs: http://localhost:8000/docs
- Questions: Check README troubleshooting section
- Issues: Review logs in terminal where service is running

---

Happy testing! 🚀
