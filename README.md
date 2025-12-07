# Contract Intelligence API

A production-grade FastAPI service for contract analysis with PDF ingestion, structured field extraction, RAG-based Q&A, and automated risk auditing.

## Features

- **PDF Ingestion**: Upload and process multiple PDF contracts
- **Field Extraction**: Extract parties, dates, terms, clauses, and signatories
- **RAG Q&A**: Semantic search and question answering with citations
- **Risk Audit**: Automated detection of risky clauses (auto-renewal, unlimited liability, etc.)
- **Streaming**: Server-Sent Events for real-time answer generation
- **Webhooks**: Event notifications for async workflows
- **Production-Ready**: Health checks, metrics, OpenAPI docs

## Architecture

```
contract-intelligence-api/
├── main.py                    # FastAPI application
├── models/
│   └── schemas.py            # Pydantic models
├── services/
│   ├── pdf_processor.py      # PDF text extraction
│   ├── extractor.py          # Structured field extraction
│   ├── rag_engine.py         # RAG Q&A engine
│   ├── audit_engine.py       # Risk detection
│   └── webhook_manager.py    # Event notifications
├── database/
│   └── db.py                 # SQLite persistence
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- (Optional) Anthropic API key for advanced RAG features

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd contract-intelligence-api
```

2. Configure environment (optional):
```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY if desired
```

3. Build and run with Docker:
```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`

### API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/healthz
- **Metrics**: http://localhost:8000/metrics

## API Endpoints

### 1. Ingest Documents

Upload PDF contracts for processing:

```bash
curl -X POST "http://localhost:8000/ingest" \
  -F "files=@contract1.pdf" \
  -F "files=@contract2.pdf"
```

**Response:**
```json
{
  "document_ids": ["uuid-1", "uuid-2"],
  "documents": [
    {
      "document_id": "uuid-1",
      "filename": "contract1.pdf",
      "pages": 5,
      "size_bytes": 123456
    }
  ],
  "message": "Successfully ingested 2 document(s)"
}
```

### 2. Extract Structured Fields

Extract parties, dates, terms, and clauses:

```bash
curl -X POST "http://localhost:8000/extract?document_id=uuid-1"
```

**Response:**
```json
{
  "document_id": "uuid-1",
  "parties": [
    {"name": "Acme Corp", "role": "party"},
    {"name": "Widget Inc", "role": "party"}
  ],
  "effective_date": "January 15, 2024",
  "term": "12 months",
  "governing_law": "State of Delaware",
  "payment_terms": "Net 30 days",
  "termination": "Either party may terminate with 30 days notice",
  "auto_renewal": "Automatically renews for successive 12-month terms",
  "liability_cap": {
    "amount": 100000.0,
    "currency": "USD",
    "description": "shall not exceed $100,000"
  },
  "signatories": [
    {"name": "John Smith", "title": "CEO"}
  ]
}
```

### 3. Ask Questions (RAG)

Question answering with citations:

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the payment terms?",
    "document_ids": ["uuid-1"]
  }'
```

**Response:**
```json
{
  "question": "What are the payment terms?",
  "answer": "The payment terms require invoices to be paid within 30 days...",
  "citations": [
    {
      "document_id": "uuid-1",
      "page": 2,
      "char_start": 1523,
      "char_end": 1698,
      "text_snippet": "Payment shall be due within thirty (30) days...",
      "relevance_score": 0.89
    }
  ],
  "document_ids": ["uuid-1"]
}
```

### 4. Streaming Q&A

Get answers with streaming tokens (SSE):

```bash
curl -N "http://localhost:8000/ask/stream?question=Who%20are%20the%20parties&document_ids=uuid-1"
```

### 5. Risk Audit

Detect risky clauses:

```bash
curl -X POST "http://localhost:8000/audit?document_id=uuid-1"
```

**Response:**
```json
{
  "document_id": "uuid-1",
  "findings": [
    {
      "issue_type": "auto_renewal_short_notice",
      "severity": "high",
      "title": "Auto-Renewal with Insufficient Notice",
      "description": "Contract auto-renews with only 15 days notice",
      "evidence": "automatically renews unless party provides 15 days notice",
      "char_start": 4523,
      "char_end": 4698,
      "recommendation": "Negotiate for 60-90 day notice period"
    },
    {
      "issue_type": "unlimited_liability",
      "severity": "high",
      "title": "Unlimited Liability Exposure",
      "description": "No liability cap found",
      "evidence": "liable for all damages arising from breach",
      "recommendation": "Negotiate a liability cap"
    }
  ],
  "risk_score": 60.0,
  "audited_at": "2024-01-15T10:30:00"
}
```

### 6. Configure Webhook

Set webhook URL for event notifications:

```bash
curl -X POST "http://localhost:8000/webhook/events?webhook_url=https://your-app.com/webhooks"
```

Events sent:
- `documents.ingested` - When documents are uploaded
- `extraction.completed` - When extraction finishes
- `audit.completed` - When audit completes

## Test Data

The following public contracts can be used for testing:

1. **Y Combinator SAFE Agreement**
   - URL: https://www.ycombinator.com/documents/
   - Type: Investment Agreement
   
2. **GitHub Terms of Service**
   - URL: https://docs.github.com/en/site-policy/github-terms/github-terms-of-service
   - Type: Terms of Service

3. **Mutual NDA Template (LawDepot)**
   - URL: https://www.lawdepot.com/contracts/non-disclosure-agreement/
   - Type: Non-Disclosure Agreement

4. **AWS Customer Agreement**
   - URL: https://aws.amazon.com/agreement/
   - Type: Service Agreement

5. **Creative Commons License**
   - URL: https://creativecommons.org/licenses/by/4.0/legalcode.txt
   - Type: License Agreement

*Note: Download these as PDFs and use them to test the API. Do not include proprietary contracts.*

## Testing

### Full Workflow Test

```bash
# 1. Upload a contract
RESPONSE=$(curl -s -X POST "http://localhost:8000/ingest" \
  -F "files=@sample_contract.pdf")

DOC_ID=$(echo $RESPONSE | jq -r '.document_ids[0]')

# 2. Extract fields
curl -X POST "http://localhost:8000/extract?document_id=$DOC_ID"

# 3. Ask a question
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d "{\"question\": \"What is the contract term?\", \"document_ids\": [\"$DOC_ID\"]}"

# 4. Run audit
curl -X POST "http://localhost:8000/audit?document_id=$DOC_ID"
```

### Health & Metrics

```bash
# Check health
curl http://localhost:8000/healthz

# View metrics
curl http://localhost:8000/metrics
```

## Risk Detection

The audit engine detects the following risks:

### High Severity
- **Auto-Renewal with Short Notice** (< 30 days)
- **Unlimited Liability** (no cap specified)

### Medium Severity
- **Broad Indemnification** (covers "any" or "all" claims)
- **Unilateral Modification Rights**
- **No Termination for Convenience**
- **Asymmetric Assignment Rights**
- **Broad Warranty Disclaimer**

### Low Severity
- **Perpetual Confidentiality**
- **Unfavorable Venue/Jurisdiction**

Each finding includes:
- Evidence text from contract
- Character position (for highlighting)
- Specific recommendation

## Configuration

### Environment Variables

- `ANTHROPIC_API_KEY` - (Optional) For advanced RAG features
- `DB_PATH` - Database file path (default: `/app/data/contracts.db`)

### Without Anthropic API Key

The system works without an API key using:
- Semantic search with sentence-transformers
- Keyword-based answer extraction
- All other features remain fully functional

With an API key, you get:
- Higher quality answers
- Better context understanding
- More natural language generation

## Development

### Local Development (without Docker)

```bash
# Install dependencies
pip install -r requirements.txt

# Run directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Project Structure

- `main.py` - FastAPI app, routes, middleware
- `models/schemas.py` - Pydantic request/response models
- `services/pdf_processor.py` - PDF text extraction with PyPDF2
- `services/extractor.py` - Regex-based field extraction
- `services/rag_engine.py` - Semantic search with sentence-transformers
- `services/audit_engine.py` - Rule-based risk detection
- `services/webhook_manager.py` - HTTP webhook delivery
- `database/db.py` - SQLite with aiosqlite

## Production Considerations

### Implemented
- ✅ Health checks (`/healthz`)
- ✅ Metrics endpoint (`/metrics`)
- ✅ Structured logging
- ✅ Error handling
- ✅ Input validation (Pydantic)
- ✅ OpenAPI documentation
- ✅ SQLite persistence
- ✅ Docker containerization

### For True Production
- Add authentication (OAuth2/JWT)
- Rate limiting (slowapi)
- PostgreSQL for multi-instance deployment
- Redis for caching embeddings
- S3/object storage for PDFs
- Async task queue (Celery/Dramatiq)
- Monitoring (Prometheus/Grafana)
- Horizontal scaling (K8s)

## Troubleshooting

### Port Already in Use
```bash
# Change port in docker-compose.yml
ports:
  - "8001:8000"  # Use 8001 instead
```

### Out of Memory
```bash
# Limit sentence-transformer memory
# In rag_engine.py, use smaller model:
# self.model = SentenceTransformer('all-MiniLM-L6-v2')  # Already optimized
```

### Slow PDF Processing
- Process large PDFs asynchronously
- Implement background tasks with FastAPI BackgroundTasks
- Use webhook for completion notification

## License

MIT License - See LICENSE file

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## Support

For issues, questions, or contributions, please open a GitHub issue.