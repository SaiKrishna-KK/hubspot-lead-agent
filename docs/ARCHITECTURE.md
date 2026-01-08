# Architecture Documentation

## System Overview

The HubSpot Lead Intake Agent is a production-ready microservice that automates the lead qualification and follow-up process using AI. It integrates three key components:

1. **RAG System** (FAISS + Sentence Transformers) - Retrieves relevant service context
2. **LLM Workflow** (Claude API) - Analyzes and generates personalized content
3. **CRM Integration** (HubSpot API) - Persists results and creates tasks

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                          Client Layer                            │
│  (Form Submission, Chat Widget, Email Parser, Webhook)          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ HTTP POST /api/v1/intake
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI Service                          │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │                    Middleware Layer                         │ │
│ │  • Request Logging (structured logs with request IDs)       │ │
│ │  • CORS handling                                            │ │
│ │  • Error handling and retries                               │ │
│ └─────────────────────────────────────────────────────────────┘ │
│                             │                                    │
│                             ▼                                    │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │                      Route Handler                          │ │
│ │  POST /intake - Main lead processing endpoint               │ │
│ │  GET  /health - Health check                                │ │
│ │  POST /rebuild-index - Rebuild vector store                 │ │
│ └─────────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │
                ┌────────────┴────────────┐
                │                         │
                ▼                         ▼
    ┌──────────────────────┐  ┌──────────────────────┐
    │   ServiceRetriever   │  │    LeadAnalyzer      │
    │   (RAG Component)    │  │  (LLM Orchestrator)  │
    └──────────────────────┘  └──────────────────────┘
                │                         │
                │                         ▼
                │             ┌──────────────────────┐
                │             │   Anthropic API      │
                │             │  (Claude 3.5 Sonnet) │
                │             └──────────────────────┘
                │
                ▼
    ┌──────────────────────┐
    │   FAISS Vector DB    │
    │ + Sentence Transform │
    └──────────────────────┘
                │
                └──────────────────────┐
                                       │
                                       ▼
                          ┌──────────────────────┐
                          │   HubSpotClient      │
                          │  (CRM Integration)   │
                          └──────────────────────┘
                                       │
                                       ▼
                          ┌──────────────────────┐
                          │    HubSpot API       │
                          │  • Contacts          │
                          │  • Deals             │
                          │  • Notes             │
                          │  • Tasks             │
                          └──────────────────────┘
```

## Component Details

### 1. FastAPI Application Layer

**File**: `src/main.py`, `src/api/routes.py`, `src/api/middleware.py`

**Responsibilities**:
- HTTP request handling
- Input validation (Pydantic models)
- Request/response logging with unique request IDs
- Error handling and HTTP status codes
- CORS configuration

**Key Features**:
- Async/await for concurrent operations
- Structured logging (JSON in production, human-readable in dev)
- OpenAPI/Swagger docs auto-generated
- Health check endpoint for monitoring

### 2. RAG Retrieval System

**File**: `src/rag/retriever.py`

**Architecture**:
```
Service Offerings (JSON)
        │
        ▼
  Text Processing
  (Title + Description + Keywords)
        │
        ▼
  Sentence Transformer Encoder
  (all-MiniLM-L6-v2)
        │
        ▼
  FAISS Index (L2 Distance)
  Dimension: 384
        │
        ▼
  Persistent Storage
  (faiss.index + documents.pkl)
```

**Workflow**:
1. On first run: Load service_offerings.json
2. Encode each service into 384-dim vector
3. Build FAISS index for fast similarity search
4. Persist to disk (cache for future runs)
5. Query time: Encode lead message, find top-K similar services
6. Return formatted context for LLM

**Performance**:
- Index build: ~2-5 seconds (one-time)
- Query time: <100ms for top-3 retrieval
- Embedding model runs locally (no API calls)

### 3. LLM Workflow Orchestrator

**File**: `src/llm/workflow.py`, `src/llm/prompts.py`

**Multi-Step Workflow**:

```
Lead Input
    │
    ├─► Step 1: Intent Classification
    │   Model: Claude 3.5 Sonnet
    │   Temp: 0.3 (deterministic)
    │   Output: sales|support|partnership|spam
    │
    ├─► Step 2: Structured Extraction
    │   Temp: 0.2 (precise)
    │   Output: JSON with budget, timeline, pain_points, etc.
    │   Validation: Pydantic ExtractedData model
    │
    ├─► Step 3: Lead Scoring
    │   Input: Intent + Extracted data
    │   Output: Score (0-100) + Suggested owner
    │
    ├─► Step 4: Summary Generation
    │   Temp: 0.5 (balanced)
    │   Output: 2-3 sentence executive summary
    │
    ├─► Step 5: Next Steps Generation
    │   Output: 1-3 actionable tasks
    │
    └─► Step 6: Follow-up Email
        Input: All previous + RAG context
        Temp: 0.6 (creative but grounded)
        Output: Personalized email body
```

**Prompt Engineering**:
- Separate prompt templates for each task (single-responsibility)
- Few-shot examples in prompts where needed
- Explicit output format instructions
- Temperature tuning per task type
- RAG context injection for grounding

**Error Handling**:
- Retry logic with exponential backoff (3 attempts)
- JSON parsing fallback for extraction step
- Default values for critical fields

### 4. HubSpot Integration

**File**: `src/integrations/hubspot.py`

**Operations**:

```
1. Create/Update Contact
   ├─► Search by email first (deduplication)
   ├─► Update if exists, create if new
   └─► Map extracted fields → HubSpot properties

2. Create Deal (conditional)
   ├─► Check: intent=='sales' AND score≥50
   ├─► Create deal with estimated value
   └─► Associate with contact

3. Add Timeline Note
   ├─► Format analysis as HTML
   └─► Attach to contact timeline

4. Create Follow-up Task
   ├─► Map urgency → task priority
   ├─► Include next steps in body
   └─► Assign to suggested owner
```

**Design Patterns**:
- **Mock Mode**: Test full workflow without API calls
- **Retry Logic**: Exponential backoff for transient failures
- **Idempotency**: Email-based deduplication for contacts
- **Graceful Degradation**: Continue on non-critical errors

### 5. Configuration Management

**File**: `src/core/config.py`

**Settings Hierarchy**:
1. Default values in Settings class
2. Override from environment variables
3. Override from .env file (development)
4. Runtime validation via Pydantic

**Key Settings**:
- `ANTHROPIC_API_KEY` - Required
- `HUBSPOT_ACCESS_TOKEN` - Required for production
- `HUBSPOT_MOCK_MODE` - Toggle real/mock integration
- `LOG_LEVEL` - Logging verbosity
- `ENVIRONMENT` - dev/staging/production

### 6. Data Models

**File**: `src/core/models.py`

**Model Hierarchy**:
```
LeadInput (Request)
    ├─ name: str
    ├─ email: EmailStr (validated)
    ├─ company: Optional[str]
    ├─ message: str
    └─ phone: Optional[str]

ExtractedData
    ├─ budget: Optional[str]
    ├─ timeline: Optional[str]
    ├─ pain_points: list[str]
    ├─ requested_services: list[str]
    ├─ urgency: UrgencyLevel (enum)
    └─ keywords: list[str]

LeadAnalysis
    ├─ intent: IntentType (enum)
    ├─ extracted_data: ExtractedData
    ├─ lead_score: int (0-100)
    ├─ suggested_owner: Optional[str]
    ├─ summary: str
    ├─ next_steps: list[str] (1-3 items)
    └─ follow_up_email: str

ProcessingResult (Response)
    ├─ request_id: str
    ├─ lead_analysis: LeadAnalysis
    ├─ hubspot_contact_id: Optional[str]
    ├─ hubspot_deal_id: Optional[str]
    ├─ processing_time_ms: float
    ├─ status: str
    └─ errors: list[str]
```

## Data Flow

### Request Processing Sequence

```
1. HTTP Request arrives
   └─► Middleware logs request start

2. Pydantic validates input
   └─► Auto-generates 400 if invalid

3. Generate unique request_id (UUID)
   └─► Used for log correlation

4. RAG Retrieval (async)
   ├─► Encode lead message
   ├─► FAISS search (top-3)
   └─► Format context string

5. LLM Analysis (sequential, 6 steps)
   ├─► Each step calls Claude API
   ├─► Retry on transient failures
   └─► Validate outputs

6. HubSpot Integration (async, parallel)
   ├─► Create/update contact
   ├─► Create deal (if qualified)
   ├─► Add note
   └─► Create task

7. Calculate metrics
   └─► Processing time, errors

8. Return ProcessingResult
   └─► Middleware logs completion
```

**Timing Breakdown** (typical):
- RAG retrieval: 50-100ms
- LLM analysis (6 steps): 2-4 seconds
- HubSpot operations: 500-1500ms
- **Total**: 3-6 seconds end-to-end

## Scalability Considerations

### Current Design
- Single-instance service
- Synchronous LLM calls (sequential)
- In-memory FAISS index
- No request queuing

### Scaling Options

**Horizontal Scaling** (multiple instances):
- Stateless design enables load balancing
- Each instance loads own FAISS index (acceptable for small index)
- Share HubSpot rate limit across instances

**Vertical Scaling**:
- Increase Claude API rate limits
- Add more RAM for larger vector indexes
- Use GPU for faster embeddings (optional)

**Optimization Opportunities**:
1. **Batch Processing**: Parallelize multiple LLM steps (requires Claude batch API)
2. **Caching**: Cache lead scores for duplicate leads (Redis)
3. **Queue**: Add message queue for async processing (Celery/RQ)
4. **Database**: Store results for analytics (PostgreSQL)

## Security Considerations

### Current Implementation
- API keys in environment variables
- HTTPS in production (termination at proxy/LB)
- Input validation via Pydantic
- No authentication on endpoints (internal service assumption)

### Production Hardening
- [ ] Add API key authentication for /intake endpoint
- [ ] Implement rate limiting per client
- [ ] Add request signature validation for webhooks
- [ ] Encrypt sensitive data at rest
- [ ] Use secrets manager (AWS Secrets Manager, HashiCorp Vault)
- [ ] Enable CORS restrictions (whitelist origins)

## Monitoring & Observability

### Structured Logging

Every operation emits logs with:
- `event`: Operation type (e.g., "lead_intake_completed")
- `request_id`: Correlation ID
- `timestamp`: ISO-8601 format
- Context fields: email, intent, score, etc.
- `duration_ms`: Operation timing

**Log Aggregation**:
- Development: Console (human-readable)
- Production: JSON → Log aggregator (Datadog, ELK, etc.)

### Metrics to Track

**Business Metrics**:
- Lead volume (per hour/day)
- Intent distribution (% sales vs support vs partnership)
- Average lead score
- Conversion rate (leads → deals created)

**Performance Metrics**:
- Request latency (p50, p95, p99)
- LLM API latency
- HubSpot API latency
- RAG retrieval time

**Reliability Metrics**:
- Error rate (4xx, 5xx)
- LLM retry rate
- HubSpot integration failure rate
- Uptime/availability

### Health Checks

**Endpoint**: `GET /api/v1/health`

**Liveness Check** (current):
- Returns 200 if service is running

**Readiness Check** (future enhancement):
- Verify Claude API connectivity
- Verify HubSpot API connectivity
- Verify FAISS index loaded

## Testing Strategy

### Unit Tests
- Individual component logic (extraction, scoring, etc.)
- Mock external APIs (Claude, HubSpot)
- Test error handling paths

### Integration Tests
- Full workflow with mock mode enabled
- Verify RAG retrieval correctness
- Test HubSpot payload formation

### End-to-End Tests
- Real API calls (dev environment)
- Verify HubSpot records created correctly
- Performance benchmarking

## Deployment Architecture

### Recommended Stack

```
┌──────────────────────────────────────┐
│     Load Balancer (nginx/ALB)        │
│  (HTTPS termination, rate limiting)  │
└────────────┬─────────────────────────┘
             │
    ┌────────┴────────┐
    ▼                 ▼
┌─────────┐      ┌─────────┐
│ App     │      │ App     │
│ Instance│      │ Instance│
│ (Docker)│      │ (Docker)│
└────┬────┘      └────┬────┘
     │                │
     └────────┬───────┘
              ▼
    ┌──────────────────┐
    │  Secrets Manager │
    │  (API Keys)      │
    └──────────────────┘
              │
              ▼
    ┌──────────────────┐
    │  Log Aggregator  │
    │  (Datadog/ELK)   │
    └──────────────────┘
```

### Container Deployment

**Dockerfile**:
- Base: Python 3.11-slim
- Multi-stage build (dependencies cached)
- Non-root user for security
- Health check configured

**Environment**:
- Kubernetes (production) or ECS/Fargate
- Auto-scaling based on CPU/request rate
- Rolling updates for zero-downtime

## Future Enhancements

### Phase 2
- [ ] PDF attachment processing (PyPDF2 + text extraction)
- [ ] Multi-language support (detect language, translate if needed)
- [ ] Historical analytics dashboard
- [ ] A/B testing for email templates

### Phase 3
- [ ] Custom ML model for scoring (fine-tuned on historical data)
- [ ] Sentiment analysis on lead messages
- [ ] Real-time Slack/Teams notifications
- [ ] Integration with calendaring (auto-schedule calls)

### Phase 4
- [ ] Multi-tenant support (serve multiple clients)
- [ ] White-label UI for lead submission
- [ ] GraphQL API (in addition to REST)
- [ ] Real-time analytics WebSocket feed
