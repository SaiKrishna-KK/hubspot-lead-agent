# HubSpot Lead Intake Agent

A production-ready AI-powered service that automates lead intake and follow-up workflows by integrating Claude AI with HubSpot CRM. Built for HubSpot partner agencies to intelligently triage, analyze, and route inbound leads.

## Overview

This service receives inbound leads (from forms, chat, email), runs them through an LLM-powered workflow to classify intent, extract structured data, score quality, and generate personalized follow-ups. Results are automatically written to HubSpot as contact/deal updates, timeline notes, and follow-up tasks.

### Key Features

- **AI-Powered Lead Analysis**: Uses Claude (Anthropic) to classify intent, extract key information, and generate insights
- **Intelligent Routing**: Scores leads and suggests appropriate owner assignment based on intent and urgency
- **RAG-Enhanced Context**: Retrieves relevant service offerings using FAISS vector search to personalize responses
- **HubSpot Integration**: Creates/updates contacts, deals, timeline notes, and tasks via HubSpot CRM API
- **Mock Mode**: Test full workflow without requiring HubSpot credentials
- **Production-Ready**: Structured logging, error handling, retry logic, and request tracking
- **Extensible Architecture**: Clean separation of concerns, easy to customize for different use cases

## Architecture

```
┌─────────────┐
│   Inbound   │
│    Lead     │ (form/chat/email)
└──────┬──────┘
       │
       v
┌─────────────────────────────────────────────────┐
│           FastAPI Service                        │
│  ┌────────────┐  ┌──────────┐  ┌─────────────┐ │
│  │    RAG     │  │   LLM    │  │  HubSpot    │ │
│  │ Retriever  │─▶│ Workflow │─▶│ Integration │ │
│  └────────────┘  └──────────┘  └─────────────┘ │
│   (FAISS)        (Claude)       (CRM API)       │
└─────────────────────────────────────────────────┘
       │
       v
┌─────────────┐
│  HubSpot    │
│  Contact    │ + Deal + Notes + Tasks
│  Updated    │
└─────────────┘
```

## LLM Workflow Steps

1. **RAG Retrieval**: Fetch top 3 relevant service offerings based on lead message
2. **Intent Classification**: Classify as sales, support, partnership, or spam
3. **Data Extraction**: Extract budget, timeline, pain points, requested services, urgency
4. **Lead Scoring**: Score 0-100 and suggest owner (Sales, Partnerships, Support)
5. **Summary Generation**: Create 2-3 sentence executive summary
6. **Next Steps**: Generate 1-3 actionable next steps
7. **Follow-Up Email**: Draft personalized, context-aware response

## Quick Start

### Prerequisites

- Python 3.11+
- Anthropic API key ([get one here](https://console.anthropic.com/))
- HubSpot private app access token (optional for testing, required for production)

### Installation

```bash
# Clone or navigate to the project
cd hubspot-lead-agent

# Install dependencies
pip install -r requirements.txt
# OR using poetry
poetry install

# Configure environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### Configuration

Edit `.env`:

```bash
# Required: Your Claude API key
ANTHROPIC_API_KEY=sk-ant-...

# Optional: HubSpot credentials (leave mock mode on for testing)
HUBSPOT_ACCESS_TOKEN=pat-na1-...
HUBSPOT_MOCK_MODE=true

# Optional: Customize settings
LOG_LEVEL=INFO
ENVIRONMENT=development
```

### Run the Service

```bash
# Development mode with auto-reload
python src/main.py

# Or using uvicorn directly
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

The service will be available at `http://localhost:8000`

- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health

## Usage

### Process a Lead

Send a POST request to `/api/v1/intake`:

```bash
curl -X POST "http://localhost:8000/api/v1/intake" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Sarah Chen",
    "email": "sarah.chen@techcorp.com",
    "company": "TechCorp Inc",
    "message": "We are looking to migrate from Salesforce to HubSpot for our sales team of 50 reps. We need this done within the next 2 months and have a budget of $75k. Our main pain point is the lack of marketing automation integration.",
    "phone": "+1-555-0123"
  }'
```

### Example Response

```json
{
  "request_id": "a3f7d8e9-4b2c-4e5f-9d1a-3c8b7e6f9a2d",
  "lead_analysis": {
    "intent": "sales",
    "extracted_data": {
      "budget": "$75,000",
      "timeline": "2 months",
      "pain_points": [
        "Lack of marketing automation integration with current CRM",
        "Need for unified sales and marketing platform"
      ],
      "requested_services": [
        "CRM Migration",
        "HubSpot Implementation",
        "Marketing Automation"
      ],
      "urgency": "high",
      "keywords": ["salesforce migration", "sales team", "marketing automation"]
    },
    "lead_score": 92,
    "suggested_owner": "Sales",
    "summary": "TechCorp Inc is a qualified enterprise lead seeking urgent Salesforce to HubSpot migration for 50 sales reps with a clear budget of $75k and 2-month timeline. They're experiencing pain from lack of marketing automation integration.",
    "next_steps": [
      "Schedule discovery call within 24 hours to discuss migration requirements",
      "Send case study of similar Salesforce-to-HubSpot enterprise migration",
      "Prepare technical scoping document for 50-user implementation"
    ],
    "follow_up_email": "Hi Sarah,\n\nThank you for reaching out about migrating TechCorp's sales team to HubSpot..."
  },
  "hubspot_contact_id": "mock-contact-a3f7d8e9",
  "hubspot_deal_id": "mock-deal-4b2c8e5f",
  "processing_time_ms": 3847.2,
  "status": "success",
  "errors": []
}
```

### Additional Endpoints

**Health Check**:
```bash
curl http://localhost:8000/api/v1/health
```

**Rebuild Vector Index** (after updating service_offerings.json):
```bash
curl -X POST http://localhost:8000/api/v1/rebuild-index
```

## HubSpot Integration

### Setup

1. **Create a Private App in HubSpot**:
   - Go to Settings → Integrations → Private Apps
   - Create new private app
   - Grant required scopes (required scopes vary by endpoint):
     - `crm.objects.contacts.write`
     - `crm.objects.contacts.read`
     - `crm.objects.deals.write`
     - `crm.objects.deals.read`
     - `crm.objects.notes.write`
     - `crm.objects.tasks.write`
   - Copy the access token
   - **Note**: Configure scopes on the private app based on which CRM objects you'll access

2. **Configure Environment**:
   ```bash
   HUBSPOT_ACCESS_TOKEN=pat-na1-your-token-here
   HUBSPOT_MOCK_MODE=false  # Enable real integration
   ```

3. **Test Integration**:
   Send a test lead through `/api/v1/intake` and verify:
   - Contact is created/updated in HubSpot
   - Deal is created (for qualified sales leads with score ≥50)
   - Timeline note appears with AI analysis
   - Follow-up task is assigned

### What Gets Written to HubSpot

**Contact Properties**:
- Standard fields: email, firstname, lastname, company, phone
- Custom fields: lead_score, timeline, budget, hs_lead_status

**Deal** (created for sales leads with score ≥50):
- Deal name: `{Company} - {Intent}`
- Stage: Appointment Scheduled
- Amount: Estimated based on lead score and services

**Timeline Note**:
- HTML-formatted summary with:
  - Intent, score, urgency
  - Extracted pain points and services
  - Recommended next steps

**Task**:
- Subject: `Follow up: {Intent} lead ({Urgency} urgency)`
- Body: List of recommended next steps
- Priority: Mapped from urgency level

## Customization

### Adding Service Offerings

Edit `data/service_offerings.json`:

```json
{
  "id": "new-service",
  "title": "Service Name",
  "description": "Detailed description for RAG context",
  "keywords": ["keyword1", "keyword2", "keyword3"]
}
```

Then rebuild the vector index:
```bash
curl -X POST http://localhost:8000/api/v1/rebuild-index
```

### Adjusting Prompts

Edit templates in `src/llm/prompts.py` to customize:
- Intent classification logic
- Extraction fields
- Scoring criteria
- Email tone and structure

### Field Mapping

Modify `src/integrations/hubspot.py` to map extracted fields to different HubSpot properties:

```python
properties = {
    "email": lead.email,
    "custom_field": analysis.extracted_data.timeline,
    # Add your custom mappings
}
```

## Project Structure

```
hubspot-lead-agent/
├── src/
│   ├── api/              # FastAPI routes and middleware
│   │   ├── routes.py     # Main endpoints
│   │   └── middleware.py # Request logging
│   ├── core/             # Core configuration and models
│   │   ├── config.py     # Settings management
│   │   ├── logging.py    # Structured logging setup
│   │   └── models.py     # Pydantic data models
│   ├── integrations/     # External service integrations
│   │   └── hubspot.py    # HubSpot CRM client
│   ├── llm/              # LLM workflow components
│   │   ├── prompts.py    # Prompt templates
│   │   └── workflow.py   # Lead analysis orchestration
│   ├── rag/              # RAG retrieval system
│   │   └── retriever.py  # FAISS vector search
│   └── main.py           # Application entry point
├── data/
│   ├── service_offerings.json  # Service catalog for RAG
│   └── vector_store/           # FAISS index (auto-generated)
├── tests/                # Test suite (pytest)
├── config/               # Additional config files
├── docs/                 # Extended documentation
├── .env.example          # Environment template
├── requirements.txt      # Python dependencies
├── pyproject.toml        # Poetry configuration
└── README.md             # This file
```

## Development

### Running Tests

```bash
pytest tests/ -v --cov=src
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint
ruff check src/ tests/

# Type checking
mypy src/
```

### Adding Dependencies

```bash
# Using pip
pip install package-name
pip freeze > requirements.txt

# Using poetry
poetry add package-name
```

## Deployment

### Environment Variables for Production

```bash
ANTHROPIC_API_KEY=sk-ant-production-key
HUBSPOT_ACCESS_TOKEN=pat-na1-production-token
HUBSPOT_MOCK_MODE=false
LOG_LEVEL=INFO
ENVIRONMENT=production
```

### Docker Deployment (Example)

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Health Checks

Configure your orchestration platform to monitor:
- `GET /api/v1/health` should return 200
- Response time for `/api/v1/intake` (expect 2-5 seconds)

## Monitoring & Observability

### Structured Logging

All logs are JSON-formatted in production with fields:
- `request_id`: Unique identifier for request tracing
- `duration_ms`: Operation timing
- `email`: Lead email (for correlation)
- `intent`, `score`, `status`: Business metrics

Example log output:
```json
{
  "event": "lead_intake_completed",
  "request_id": "a3f7d8e9-4b2c-4e5f-9d1a-3c8b7e6f9a2d",
  "processing_time_ms": 3847.2,
  "status": "success",
  "timestamp": "2024-01-15T10:23:45.123Z"
}
```

### Key Metrics to Track

- **Request volume**: Total leads processed
- **Processing time**: p50, p95, p99 latencies
- **Lead scores**: Distribution of scores (0-100)
- **Intent breakdown**: % sales vs support vs partnership vs spam
- **Error rate**: Failed requests and HubSpot integration errors
- **HubSpot operations**: Contact creates/updates, deals created, tasks created

## Troubleshooting

### Common Issues

**"ANTHROPIC_API_KEY not found"**
- Ensure `.env` file exists and contains valid API key
- Check that python-dotenv is loading the file

**"Service offerings file not found"**
- Verify `data/service_offerings.json` exists
- Check file permissions

**"HubSpot API rate limit"**
- HubSpot has plan-dependent rate limits that vary by endpoint (e.g., Search endpoints: 5 requests/second per token)
- The client handles 429 responses with exponential backoff retry logic
- Monitor for rate limit headers in responses and adjust request patterns accordingly
- Consider batching operations for high volume

**Vector index errors**
- Delete `data/vector_store/` folder and restart (will rebuild)
- Ensure write permissions to `data/` directory

## Webhook Integration

To receive leads automatically from HubSpot workflows:

1. **Create endpoint in HubSpot**:
   - Workflows → Create workflow → Form submission trigger
   - Add webhook action pointing to `https://your-domain.com/api/v1/intake`

2. **Map form fields to JSON payload**:
   ```json
   {
     "name": "{{contact.firstname}} {{contact.lastname}}",
     "email": "{{contact.email}}",
     "company": "{{contact.company}}",
     "message": "{{form.message}}",
     "phone": "{{contact.phone}}"
   }
   ```

3. **Secure the endpoint** (add authentication):
   - Implement API key validation
   - Use HubSpot signature verification

## Future Enhancements

Potential improvements for v2:
- [ ] PDF attachment processing (extract text from uploaded RFPs)
- [ ] Multi-language support for international leads
- [ ] A/B testing for follow-up email templates
- [ ] Integration with Slack for real-time lead notifications
- [ ] Historical lead analysis and trend reporting
- [ ] Custom ML model for lead scoring (fine-tuned on historical data)
- [ ] Webhook signature verification for security
- [ ] Rate limiting and request throttling

## License

MIT License - feel free to use this as a foundation for your own projects.

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass and code is formatted
5. Submit a pull request

## Support

For issues or questions:
- Check the troubleshooting section above
- Review FastAPI docs: https://fastapi.tiangolo.com/
- Review Anthropic API docs: https://docs.anthropic.com/
- Review HubSpot API docs: https://developers.hubspot.com/

---

Built with FastAPI, Claude AI, and HubSpot CRM.
