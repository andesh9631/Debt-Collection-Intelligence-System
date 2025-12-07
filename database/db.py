"""
Database Layer
Simple in-memory storage with optional SQLite persistence
"""
import sqlite3
import json
import os

from typing import Optional, Dict, Any, List
from datetime import datetime
import aiosqlite


class Database:
    """Database layer for contract storage"""
    
    def __init__(self):
        self.db_path = os.getenv("DB_PATH", "/app/data/contracts.db")
        self.conn = None
    
    async def initialize(self):
        """Initialize database and create tables"""
        # Ensure data directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        self.conn = await aiosqlite.connect(self.db_path)
        
        # Create tables
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                doc_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT,
                uploaded_at TEXT
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS extractions (
                doc_id TEXT PRIMARY KEY,
                extraction_data TEXT NOT NULL,
                extracted_at TEXT,
                FOREIGN KEY (doc_id) REFERENCES documents(doc_id)
            )
        """)
        
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS audits (
                doc_id TEXT PRIMARY KEY,
                audit_data TEXT NOT NULL,
                audited_at TEXT,
                FOREIGN KEY (doc_id) REFERENCES documents(doc_id)
            )
        """)
        
        await self.conn.commit()
    
    async def store_document(
        self,
        doc_id: str,
        filename: str,
        content: str,
        metadata: Dict,
        uploaded_at: datetime
    ):
        """Store document"""
        await self.conn.execute(
            """INSERT INTO documents (doc_id, filename, content, metadata, uploaded_at)
               VALUES (?, ?, ?, ?, ?)""",
            (doc_id, filename, content, json.dumps(metadata), uploaded_at.isoformat())
        )
        await self.conn.commit()
    
    async def get_document(self, doc_id: str) -> Optional[Dict]:
        """Retrieve document by ID"""
        cursor = await self.conn.execute(
            "SELECT * FROM documents WHERE doc_id = ?",
            (doc_id,)
        )
        row = await cursor.fetchone()
        
        if not row:
            return None
        
        return {
            "doc_id": row[0],
            "filename": row[1],
            "content": row[2],
            "metadata": json.loads(row[3]) if row[3] else {},
            "uploaded_at": row[4]
        }
    
    async def list_documents(self) -> List[Dict]:
        """List all documents"""
        cursor = await self.conn.execute(
            "SELECT doc_id, filename, uploaded_at FROM documents"
        )
        rows = await cursor.fetchall()
        
        return [
            {
                "doc_id": row[0],
                "filename": row[1],
                "uploaded_at": row[2]
            }
            for row in rows
        ]
    
    async def store_extraction(self, doc_id: str, extraction: Dict):
        """Store extraction results"""
        await self.conn.execute(
            """INSERT OR REPLACE INTO extractions (doc_id, extraction_data, extracted_at)
               VALUES (?, ?, ?)""",
            (doc_id, json.dumps(extraction), datetime.utcnow().isoformat())
        )
        await self.conn.commit()
    
    async def get_extraction(self, doc_id: str) -> Optional[Dict]:
        """Get extraction results"""
        cursor = await self.conn.execute(
            "SELECT extraction_data FROM extractions WHERE doc_id = ?",
            (doc_id,)
        )
        row = await cursor.fetchone()
        
        if not row:
            return None
        
        return json.loads(row[0])
    
    async def store_audit(self, doc_id: str, findings: List[Dict]):
        """Store audit results"""
        audit_data = {
            "findings": findings,
            "audited_at": datetime.utcnow().isoformat()
        }
        
        await self.conn.execute(
            """INSERT OR REPLACE INTO audits (doc_id, audit_data, audited_at)
               VALUES (?, ?, ?)""",
            (doc_id, json.dumps(audit_data), datetime.utcnow().isoformat())
        )
        await self.conn.commit()
    
    async def get_audit(self, doc_id: str) -> Optional[Dict]:
        """Get audit results"""
        cursor = await self.conn.execute(
            "SELECT audit_data FROM audits WHERE doc_id = ?",
            (doc_id,)
        )
        row = await cursor.fetchone()
        
        if not row:
            return None
        
        return json.loads(row[0])
    
    async def health_check(self) -> bool:
        """Check database health"""
        try:
            await self.conn.execute("SELECT 1")
            return True
        except:
            return False
    
    async def close(self):
        """Close database connection"""
        if self.conn:
            await self.conn.close()