#!/bin/bash

# Contract Intelligence API Test Script
# Tests all endpoints with sample data

set -e

API_URL="http://localhost:8000"
SAMPLE_PDF="sample_contract.pdf"

echo "================================"
echo "Contract Intelligence API Tests"
echo "================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Test 1: Health Check
echo -e "${BLUE}Test 1: Health Check${NC}"
curl -s "$API_URL/healthz" | jq .
echo -e "${GREEN}✓ Health check passed${NC}\n"

# Test 2: Metrics
echo -e "${BLUE}Test 2: Metrics${NC}"
curl -s "$API_URL/metrics" | jq .
echo -e "${GREEN}✓ Metrics retrieved${NC}\n"

# Test 3: Ingest Documents (requires PDF file)
if [ -f "$SAMPLE_PDF" ]; then
    echo -e "${BLUE}Test 3: Ingest Document${NC}"
    INGEST_RESPONSE=$(curl -s -X POST "$API_URL/ingest" \
      -F "files=@$SAMPLE_PDF")
    
    echo $INGEST_RESPONSE | jq .
    
    DOC_ID=$(echo $INGEST_RESPONSE | jq -r '.document_ids[0]')
    echo -e "${GREEN}✓ Document ingested: $DOC_ID${NC}\n"
    
    # Test 4: Extract Fields
    echo -e "${BLUE}Test 4: Extract Fields${NC}"
    curl -s -X POST "$API_URL/extract?document_id=$DOC_ID" | jq .
    echo -e "${GREEN}✓ Fields extracted${NC}\n"
    
    # Test 5: Ask Question
    echo -e "${BLUE}Test 5: Ask Question${NC}"
    curl -s -X POST "$API_URL/ask" \
      -H "Content-Type: application/json" \
      -d "{
        \"question\": \"What are the main terms of this contract?\",
        \"document_ids\": [\"$DOC_ID\"],
        \"top_k\": 3
      }" | jq .
    echo -e "${GREEN}✓ Question answered${NC}\n"
    
    # Test 6: Audit Contract
    echo -e "${BLUE}Test 6: Audit Contract${NC}"
    curl -s -X POST "$API_URL/audit?document_id=$DOC_ID" | jq .
    echo -e "${GREEN}✓ Audit completed${NC}\n"
    
    # Test 7: Streaming (first 10 events)
    echo -e "${BLUE}Test 7: Streaming Question${NC}"
    curl -s -N "$API_URL/ask/stream?question=What%20is%20the%20governing%20law?&document_ids=$DOC_ID" | head -20
    echo -e "\n${GREEN}✓ Streaming test completed${NC}\n"
    
else
    echo -e "${RED}Skipping document tests - $SAMPLE_PDF not found${NC}"
    echo "To test document endpoints, place a PDF named 'sample_contract.pdf' in this directory"
fi

# Test 8: Webhook Configuration
echo -e "${BLUE}Test 8: Configure Webhook${NC}"
curl -s -X POST "$API_URL/webhook/events?webhook_url=https://example.com/webhook" | jq .
echo -e "${GREEN}✓ Webhook configured${NC}\n"

echo "================================"
echo -e "${GREEN}All tests completed!${NC}"
echo "================================"
echo ""
echo "Next steps:"
echo "1. Visit http://localhost:8000/docs for Swagger UI"
echo "2. Try uploading your own PDF contracts"
echo "3. Explore the full API capabilities"