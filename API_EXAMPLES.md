# API Examples & Usage Patterns

Complete examples for using the Contract Intelligence API.

## Table of Contents

1. [Basic Operations](#basic-operations)
2. [Complete Workflow](#complete-workflow)
3. [Advanced Queries](#advanced-queries)
4. [Error Handling](#error-handling)
5. [Python Client Examples](#python-client-examples)
6. [JavaScript Client Examples](#javascript-client-examples)

---

## Basic Operations

### 1. Health Check

```bash
curl http://localhost:8000/healthz
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "services": {
    "database": "up",
    "rag_engine": "up",
    "pdf_processor": "up",
    "audit_engine": "up"
  }
}
```

### 2. View Metrics

```bash
curl http://localhost:8000/metrics
```

**Response:**
```json
{
  "total_documents": 15,
  "total_extractions": 12,
  "total_queries": 45,
  "total_audits": 10,
  "api_calls": 150
}
```

### 3. Ingest Single Document

```bash
curl -X POST "http://localhost:8000/ingest" \
  -F "files=@contract.pdf"
```

**Response:**
```json
{
  "document_ids": ["abc123-def456-ghi789"],
  "documents": [
    {
      "document_id": "abc123-def456-ghi789",
      "filename": "contract.pdf",
      "pages": 8,
      "size_bytes": 245678
    }
  ],
  "message": "Successfully ingested 1 document(s)"
}
```

### 4. Ingest Multiple Documents

```bash
curl -X POST "http://localhost:8000/ingest" \
  -F "files=@nda.pdf" \
  -F "files=@msa.pdf" \
  -F "files=@sow.pdf"
```

---

## Complete Workflow

### Full Contract Analysis Pipeline

```bash
#!/bin/bash

# 1. Upload contract
echo "1. Uploading contract..."
INGEST=$(curl -s -X POST "http://localhost:8000/ingest" \
  -F "files=@employment_contract.pdf")

DOC_ID=$(echo $INGEST | jq -r '.document_ids[0]')
echo "Document ID: $DOC_ID"

# 2. Extract structured fields
echo -e "\n2. Extracting fields..."
curl -s "http://localhost:8000/extract?document_id=$DOC_ID" \
  | jq '{parties, effective_date, term, governing_law}'

# 3. Ask specific questions
echo -e "\n3. Asking questions..."
curl -s -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d "{
    \"question\": \"What is the compensation structure?\",
    \"document_ids\": [\"$DOC_ID\"],
    \"top_k\": 3
  }" | jq '{answer, citations: .citations[0:2]}'

# 4. Run risk audit
echo -e "\n4. Running risk audit..."
curl -s "http://localhost:8000/audit?document_id=$DOC_ID" \
  | jq '{risk_score, findings: .findings[0:3]}'

echo -e "\nAnalysis complete!"
```

---

## Advanced Queries

### Multi-Document Query

```bash
# Query across multiple contracts
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Which contracts have auto-renewal clauses?",
    "document_ids": ["doc1", "doc2", "doc3"],
    "top_k": 10
  }'
```

### Streaming Query

```bash
# Stream answer tokens in real-time
curl -N "http://localhost:8000/ask/stream?question=What%20are%20the%20termination%20conditions&document_ids=abc123"
```

**Output (SSE format):**
```
data: {"token": "The"}
data: {"token": " termination"}
data: {"token": " conditions"}
data: {"token": " include"}
...
data: {"done": true}
```

### Complex Extraction Query

```bash
# Extract specific field details
curl -s "http://localhost:8000/extract?document_id=$DOC_ID" \
  | jq '{
      party_count: (.parties | length),
      has_liability_cap: (.liability_cap.amount != null),
      has_auto_renewal: (.auto_renewal != null),
      signatory_count: (.signatories | length)
    }'
```

### Targeted Audit

```bash
# Run audit and filter by severity
curl -s "http://localhost:8000/audit?document_id=$DOC_ID" \
  | jq '{
      high_risk: [.findings[] | select(.severity == "high")],
      risk_score
    }'
```

---

## Error Handling

### Invalid Document ID

```bash
curl -X POST "http://localhost:8000/extract?document_id=invalid-id"
```

**Response (404):**
```json
{
  "detail": "Document not found"
}
```

### Empty Question

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": ""}'
```

**Response (400):**
```json
{
  "detail": "Question cannot be empty"
}
```

### Non-PDF File

```bash
curl -X POST "http://localhost:8000/ingest" \
  -F "files=@document.docx"
```

**Response (400):**
```json
{
  "detail": "File document.docx is not a PDF"
}
```

---

## Python Client Examples

### Basic Client

```python
import requests
from pathlib import Path

class ContractAPI:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    def ingest(self, file_path):
        """Upload a contract PDF"""
        with open(file_path, 'rb') as f:
            files = {'files': f}
            response = requests.post(f"{self.base_url}/ingest", files=files)
            response.raise_for_status()
            return response.json()
    
    def extract(self, document_id):
        """Extract structured fields"""
        response = requests.post(
            f"{self.base_url}/extract",
            params={"document_id": document_id}
        )
        response.raise_for_status()
        return response.json()
    
    def ask(self, question, document_ids=None, top_k=5):
        """Ask a question"""
        payload = {
            "question": question,
            "document_ids": document_ids,
            "top_k": top_k
        }
        response = requests.post(
            f"{self.base_url}/ask",
            json=payload
        )
        response.raise_for_status()
        return response.json()
    
    def audit(self, document_id):
        """Run risk audit"""
        response = requests.post(
            f"{self.base_url}/audit",
            params={"document_id": document_id}
        )
        response.raise_for_status()
        return response.json()

# Usage
api = ContractAPI()

# Upload
result = api.ingest("employment_contract.pdf")
doc_id = result['document_ids'][0]

# Extract
fields = api.extract(doc_id)
print(f"Parties: {fields['parties']}")
print(f"Term: {fields['term']}")

# Ask
answer = api.ask("What is the notice period?", [doc_id])
print(f"Answer: {answer['answer']}")

# Audit
audit = api.audit(doc_id)
print(f"Risk Score: {audit['risk_score']}")
for finding in audit['findings']:
    print(f"- {finding['title']} ({finding['severity']})")
```

### Async Client

```python
import aiohttp
import asyncio

class AsyncContractAPI:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    async def ingest(self, file_path):
        async with aiohttp.ClientSession() as session:
            with open(file_path, 'rb') as f:
                data = aiohttp.FormData()
                data.add_field('files', f)
                async with session.post(f"{self.base_url}/ingest", data=data) as resp:
                    return await resp.json()
    
    async def ask(self, question, document_ids=None):
        async with aiohttp.ClientSession() as session:
            payload = {"question": question, "document_ids": document_ids}
            async with session.post(f"{self.base_url}/ask", json=payload) as resp:
                return await resp.json()
    
    async def analyze_contract(self, file_path):
        """Complete analysis pipeline"""
        # Upload
        ingest_result = await self.ingest(file_path)
        doc_id = ingest_result['document_ids'][0]
        
        # Run extraction, Q&A, and audit in parallel
        async with aiohttp.ClientSession() as session:
            tasks = [
                session.post(f"{self.base_url}/extract", params={"document_id": doc_id}),
                session.post(f"{self.base_url}/audit", params={"document_id": doc_id})
            ]
            responses = await asyncio.gather(*tasks)
            
            extraction = await responses[0].json()
            audit = await responses[1].json()
            
            return {
                "document_id": doc_id,
                "extraction": extraction,
                "audit": audit
            }

# Usage
api = AsyncContractAPI()
result = asyncio.run(api.analyze_contract("contract.pdf"))
print(result)
```

---

## JavaScript Client Examples

### Fetch API

```javascript
class ContractAPI {
  constructor(baseURL = 'http://localhost:8000') {
    this.baseURL = baseURL;
  }

  async ingest(file) {
    const formData = new FormData();
    formData.append('files', file);
    
    const response = await fetch(`${this.baseURL}/ingest`, {
      method: 'POST',
      body: formData
    });
    
    return response.json();
  }

  async extract(documentId) {
    const response = await fetch(
      `${this.baseURL}/extract?document_id=${documentId}`,
      { method: 'POST' }
    );
    return response.json();
  }

  async ask(question, documentIds = null, topK = 5) {
    const response = await fetch(`${this.baseURL}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, document_ids: documentIds, top_k: topK })
    });
    return response.json();
  }

  async audit(documentId) {
    const response = await fetch(
      `${this.baseURL}/audit?document_id=${documentId}`,
      { method: 'POST' }
    );
    return response.json();
  }

  async *askStream(question, documentIds = null) {
    const params = new URLSearchParams({
      question,
      document_ids: documentIds?.join(',') || ''
    });
    
    const response = await fetch(`${this.baseURL}/ask/stream?${params}`);
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      const text = decoder.decode(value);
      const lines = text.split('\n');
      
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = JSON.parse(line.slice(6));
          yield data;
        }
      }
    }
  }
}

// Usage
const api = new ContractAPI();

// File upload from input
const fileInput = document.getElementById('fileInput');
fileInput.addEventListener('change', async (e) => {
  const file = e.target.files[0];
  const result = await api.ingest(file);
  const docId = result.document_ids[0];
  
  // Extract and display
  const fields = await api.extract(docId);
  console.log('Parties:', fields.parties);
  
  // Run audit
  const audit = await api.audit(docId);
  console.log('Risk Score:', audit.risk_score);
});

// Streaming example
async function streamAnswer(question, docIds) {
  for await (const chunk of api.askStream(question, docIds)) {
    if (chunk.token) {
      document.getElementById('answer').textContent += chunk.token;
    }
  }
}
```

### React Hook

```javascript
import { useState } from 'react';

export function useContractAPI(baseURL = 'http://localhost:8000') {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const ingest = async (files) => {
    setLoading(true);
    setError(null);
    
    try {
      const formData = new FormData();
      files.forEach(file => formData.append('files', file));
      
      const response = await fetch(`${baseURL}/ingest`, {
        method: 'POST',
        body: formData
      });
      
      if (!response.ok) throw new Error('Upload failed');
      return await response.json();
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  };

  const analyze = async (documentId) => {
    setLoading(true);
    
    try {
      const [extraction, audit] = await Promise.all([
        fetch(`${baseURL}/extract?document_id=${documentId}`, { method: 'POST' }),
        fetch(`${baseURL}/audit?document_id=${documentId}`, { method: 'POST' })
      ]);
      
      return {
        extraction: await extraction.json(),
        audit: await audit.json()
      };
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  };

  return { ingest, analyze, loading, error };
}
```

---

## Webhook Configuration

### Setup Webhook

```bash
curl -X POST "http://localhost:8000/webhook/events?webhook_url=https://your-app.com/webhooks/contracts"
```

### Example Webhook Receiver (Express.js)

```javascript
app.post('/webhooks/contracts', express.json(), (req, res) => {
  const { event_type, timestamp, data } = req.body;
  
  console.log(`Received event: ${event_type} at ${timestamp}`);
  
  switch (event_type) {
    case 'documents.ingested':
      console.log(`Documents: ${data.document_ids.join(', ')}`);
      // Trigger downstream processing
      break;
    
    case 'extraction.completed':
      console.log(`Extraction done for: ${data.document_id}`);
      break;
    
    case 'audit.completed':
      console.log(`Audit completed: Risk score ${data.risk_score}`);
      break;
  }
  
  res.sendStatus(200);
});
```

---

## Tips & Best Practices

### 1. Batch Processing

```bash
# Process multiple contracts efficiently
for contract in contracts/*.pdf; do
  echo "Processing: $contract"
  DOC_ID=$(curl -s -X POST "http://localhost:8000/ingest" \
    -F "files=@$contract" | jq -r '.document_ids[0]')
  
  # Extract and audit in parallel
  curl -s "http://localhost:8000/extract?document_id=$DOC_ID" &
  curl -s "http://localhost:8000/audit?document_id=$DOC_ID" &
  wait
done
```

### 2. Error Handling

```python
def safe_api_call(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except requests.HTTPError as e:
        if e.response.status_code == 404:
            print("Document not found")
        elif e.response.status_code == 400:
            print(f"Bad request: {e.response.json()['detail']}")
        else:
            print(f"API error: {e}")
        return None
```

### 3. Caching Results

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def get_extraction(doc_id):
    return api.extract(doc_id)
```

---

**For more examples, see the test_api.sh script and /docs endpoint.**