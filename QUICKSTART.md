# Quick Start Guide

Get the Contract Intelligence API running in under 5 minutes.

## Prerequisites

- Docker & Docker Compose installed
- (Optional) Anthropic API key from https://console.anthropic.com/

## Step 1: Clone & Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd contract-intelligence-api

# Create directories
mkdir -p models services database data
touch models/__init__.py services/__init__.py database/__init__.py

# Configure environment (optional)
cp .env.example .env
# Edit .env and add ANTHROPIC_API_KEY if you have one
```

## Step 2: Start the API

```bash
# Build and run with Docker Compose
docker-compose up --build

# Or run in detached mode
docker-compose up -d --build
```

**Expected Output:**
```
✓ Contract Intelligence API initialized
INFO:     Uvicorn running on http://0.0.0.0:8000
```

## Step 3: Verify It's Running

Open your browser and visit:
- **Swagger UI**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/healthz

Or use curl:
```bash
curl http://localhost:8000/healthz
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00",
  "services": {
    "database": "up",
    "rag_engine": "up",
    "pdf_processor": "up",
    "audit_engine": "up"
  }
}
```

## Step 4: Test with Sample Contract

### Option A: Use the Test Script

```bash
# Place a PDF named 'sample_contract.pdf' in the directory
chmod +x test_api.sh
./test_api.sh
```

### Option B: Manual Testing

```bash
# 1. Upload a contract
curl -X POST "http://localhost:8000/ingest" \
  -F "files=@your_contract.pdf" \
  > response.json

# Get the document ID
DOC_ID=$(cat response.json | jq -r '.document_ids[0]')
echo "Document ID: $DOC_ID"

# 2. Extract fields
curl "http://localhost:8000/extract?document_id=$DOC_ID" | jq .

# 3. Ask a question
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d "{
    \"question\": \"What are the payment terms?\",
    \"document_ids\": [\"$DOC_ID\"]
  }" | jq .

# 4. Run risk audit
curl "http://localhost:8000/audit?document_id=$DOC_ID" | jq .
```

## Step 5: Explore the API

Visit **http://localhost:8000/docs** for interactive documentation where you can:
- Try all endpoints directly in the browser
- See request/response schemas
- Download OpenAPI specification

## Common Commands

```bash
# Stop the API
docker-compose down

# View logs
docker-compose logs -f

# Restart after changes
docker-compose restart

# Rebuild after code changes
docker-compose up --build

# Remove all data and start fresh
docker-compose down -v
rm -rf data/*
docker-compose up --build
```

## Troubleshooting

### Port 8000 Already in Use

Edit `docker-compose.yml`:
```yaml
ports:
  - "8001:8000"  # Change to different port
```

### Permission Denied on test_api.sh

```bash
chmod +x test_api.sh
```

### Out of Disk Space

The sentence-transformer model is ~80MB. Ensure you have at least 500MB free.

### API Key Issues

The API works without an Anthropic API key. You'll get:
- ✅ Full semantic search
- ✅ All endpoints functional
- ⚠️ Simpler answers (keyword-based vs. Claude-powered)

To add the API key later:
```bash
# Edit .env
echo "ANTHROPIC_API_KEY=sk-ant-your-key-here" >> .env

# Restart
docker-compose restart
```

## Where to Find Test Contracts

Download these public contracts to test:

1. **Y Combinator SAFE**
   ```bash
   wget https://www.ycombinator.com/documents/SAFE_Cap.pdf
   ```

2. **Creative Commons License**
   ```bash
   wget https://creativecommons.org/licenses/by/4.0/legalcode.txt
   # Convert to PDF using any tool
   ```

3. **Search for**: "sample NDA PDF", "sample MSA PDF", "public domain contract"

**⚠️ Never upload confidential or proprietary contracts to test systems**

## Next Steps

1. **Read the full README.md** for detailed documentation
2. **Check PROJECT_SUMMARY.md** for architecture details
3. **Customize extraction rules** in `services/extractor.py`
4. **Add custom audit rules** in `services/audit_engine.py`
5. **Integrate webhooks** into your workflow

## Getting Help

- **API Documentation**: http://localhost:8000/docs
- **Health Status**: http://localhost:8000/healthz
- **Metrics**: http://localhost:8000/metrics
- **GitHub Issues**: [repository-url]/issues

---

**You're ready to start analyzing contracts! 🚀**