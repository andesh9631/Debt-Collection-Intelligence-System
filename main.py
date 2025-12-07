"""
Contract Intelligence API - Main Application
Production-grade FastAPI service for contract analysis
"""
import os
import uuid
import json
import asyncio
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import uvicorn

from services.pdf_processor import PDFProcessor
from services.extractor import ContractExtractor
from services.rag_engine import RAGEngine
from services.audit_engine import AuditEngine
from services.webhook_manager import WebhookManager
from database.db import Database
from models.schemas import (
    IngestResponse, ExtractResponse, AskRequest, AskResponse,
    AuditResponse, HealthResponse, MetricsResponse
)


# Metrics storage
metrics = {
    "total_documents": 0,
    "total_extractions": 0,
    "total_queries": 0,
    "total_audits": 0,
    "api_calls": 0
}

# Global instances
db = Database()
pdf_processor = PDFProcessor()
extractor = ContractExtractor()
rag_engine = RAGEngine()
audit_engine = AuditEngine()
webhook_manager = WebhookManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    await db.initialize()
    await rag_engine.initialize()
    print("✓ Contract Intelligence API initialized")
    yield
    # Shutdown
    await db.close()
    print("✓ Contract Intelligence API shutdown")


app = FastAPI(
    title="Contract Intelligence API",
    description="Production-grade contract analysis with PDF ingestion, extraction, RAG Q&A, and risk auditing",
    version="1.0.0",
    lifespan=lifespan
)


@app.middleware("http")
async def metrics_middleware(request, call_next):
    """Track API calls"""
    metrics["api_calls"] += 1
    response = await call_next(request)
    return response


@app.post("/ingest", response_model=IngestResponse)
async def ingest_documents(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Upload 1..n PDF contracts for processing
    
    Returns document IDs and metadata for each uploaded file
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    document_ids = []
    documents_metadata = []
    
    for file in files:
        if not file.filename.endswith('.pdf'):
            raise HTTPException(
                status_code=400, 
                detail=f"File {file.filename} is not a PDF"
            )
        
        # Generate document ID
        doc_id = str(uuid.uuid4())
        
        # Read file content
        content = await file.read()
        
        # Process PDF
        extracted_text, metadata = await pdf_processor.process_pdf(content, file.filename)
        
        # Store in database
        await db.store_document(
            doc_id=doc_id,
            filename=file.filename,
            content=extracted_text,
            metadata=metadata,
            uploaded_at=datetime.utcnow()
        )
        
        # Index for RAG
        await rag_engine.index_document(doc_id, extracted_text, metadata)
        
        document_ids.append(doc_id)
        documents_metadata.append({
            "document_id": doc_id,
            "filename": file.filename,
            "pages": metadata.get("pages", 0),
            "size_bytes": len(content)
        })
        
        metrics["total_documents"] += 1
    
    # Trigger webhook if configured
    if webhook_manager.has_webhook():
        background_tasks.add_task(
            webhook_manager.send_event,
            "documents.ingested",
            {"document_ids": document_ids, "count": len(document_ids)}
        )
    
    return IngestResponse(
        document_ids=document_ids,
        documents=documents_metadata,
        message=f"Successfully ingested {len(document_ids)} document(s)"
    )


@app.post("/extract", response_model=ExtractResponse)
async def extract_fields(document_id: str):
    """
    Extract structured fields from a contract
    
    Returns: parties, dates, terms, clauses, signatories, etc.
    """
    # Retrieve document
    doc = await db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Extract structured fields
    extracted = await extractor.extract_contract_fields(doc["content"], doc["metadata"])
    
    # Store extraction results
    await db.store_extraction(document_id, extracted)
    
    metrics["total_extractions"] += 1
    
    return ExtractResponse(
        document_id=document_id,
        **extracted
    )


@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """
    RAG-based question answering over contracts
    
    Returns answer with citations (document_id + page/char ranges)
    """
    if not request.question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    # Query RAG engine
    answer, citations = await rag_engine.answer_question(
        question=request.question,
        document_ids=request.document_ids,
        top_k=request.top_k or 5
    )
    
    metrics["total_queries"] += 1
    
    return AskResponse(
        question=request.question,
        answer=answer,
        citations=citations,
        document_ids=request.document_ids or []
    )


@app.get("/ask/stream")
async def ask_question_stream(
    question: str,
    document_ids: Optional[str] = None,
    top_k: int = 5
):
    """
    Streaming SSE endpoint for question answering
    
    Returns tokens as they're generated
    """
    if not question:
        raise HTTPException(status_code=400, detail="Question parameter required")
    
    doc_ids = document_ids.split(",") if document_ids else None
    
    async def generate_stream():
        """Generate SSE stream"""
        try:
            async for token in rag_engine.answer_question_stream(
                question=question,
                document_ids=doc_ids,
                top_k=top_k
            ):
                yield f"data: {json.dumps({'token': token})}\n\n"
            
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream"
    )


@app.post("/audit", response_model=AuditResponse)
async def audit_contract(document_id: str):
    """
    Run risk analysis on contract clauses
    
    Detects: auto-renewal issues, unlimited liability, broad indemnity, etc.
    """
    # Retrieve document
    doc = await db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get extraction if available
    extraction = await db.get_extraction(document_id)
    
    # Run audit
    findings = await audit_engine.audit_contract(
        content=doc["content"],
        extraction=extraction,
        metadata=doc["metadata"]
    )
    
    # Store audit results
    await db.store_audit(document_id, findings)
    
    metrics["total_audits"] += 1
    
    return AuditResponse(
        document_id=document_id,
        findings=findings,
        risk_score=audit_engine.calculate_risk_score(findings),
        audited_at=datetime.utcnow().isoformat()
    )


@app.post("/webhook/events")
async def configure_webhook(webhook_url: str):
    """
    Configure webhook URL for async event notifications
    """
    if not webhook_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Invalid webhook URL")
    
    webhook_manager.set_webhook(webhook_url)
    
    return {
        "message": "Webhook configured successfully",
        "webhook_url": webhook_url
    }


@app.get("/healthz", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    db_healthy = await db.health_check()
    rag_healthy = await rag_engine.health_check()
    
    status = "healthy" if (db_healthy and rag_healthy) else "degraded"
    
    return HealthResponse(
        status=status,
        timestamp=datetime.utcnow().isoformat(),
        services={
            "database": "up" if db_healthy else "down",
            "rag_engine": "up" if rag_healthy else "down",
            "pdf_processor": "up",
            "audit_engine": "up"
        }
    )


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    """Basic metrics endpoint"""
    return MetricsResponse(**metrics)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )