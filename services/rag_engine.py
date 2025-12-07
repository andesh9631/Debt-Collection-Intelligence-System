"""
RAG (Retrieval-Augmented Generation) Engine
Implements semantic search and question answering over contracts
"""
import os
import re
from typing import List, Optional, Tuple, AsyncGenerator
import numpy as np
from sentence_transformers import SentenceTransformer
import anthropic


class RAGEngine:
    """Semantic search and QA over contract documents"""
    
    def __init__(self):
        self.model = None
        self.document_embeddings = {}
        self.document_chunks = {}
        self.chunk_size = 512
        self.chunk_overlap = 50
        self.anthropic_client = None
    
    async def initialize(self):
        """Initialize embedding model and Anthropic client"""
        # Load sentence transformer for embeddings
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Initialize Anthropic client if API key available
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key:
            self.anthropic_client = anthropic.Anthropic(api_key=api_key)
        else:
            print("Warning: ANTHROPIC_API_KEY not set. Using fallback answering.")
    
    async def index_document(self, doc_id: str, content: str, metadata: dict):
        """
        Index document for semantic search
        
        Creates embeddings for document chunks
        """
        # Split into chunks
        chunks = self._create_chunks(content)
        
        # Create embeddings
        chunk_texts = [chunk["text"] for chunk in chunks]
        embeddings = self.model.encode(chunk_texts)
        
        # Store
        self.document_chunks[doc_id] = chunks
        self.document_embeddings[doc_id] = embeddings
    
    def _create_chunks(self, text: str) -> List[dict]:
        """Split text into overlapping chunks"""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunk_text = ' '.join(chunk_words)
            
            chunks.append({
                "text": chunk_text,
                "char_start": text.find(chunk_text),
                "char_end": text.find(chunk_text) + len(chunk_text)
            })
        
        return chunks
    
    async def answer_question(
        self,
        question: str,
        document_ids: Optional[List[str]] = None,
        top_k: int = 5
    ) -> Tuple[str, List[dict]]:
        """
        Answer question using RAG
        
        Returns: (answer, citations)
        """
        # Retrieve relevant chunks
        relevant_chunks = await self._retrieve_chunks(question, document_ids, top_k)
        
        if not relevant_chunks:
            return "I couldn't find relevant information in the documents to answer this question.", []
        
        # Generate answer
        answer = await self._generate_answer(question, relevant_chunks)
        
        # Format citations
        citations = self._create_citations(relevant_chunks)
        
        return answer, citations
    
    async def answer_question_stream(
        self,
        question: str,
        document_ids: Optional[List[str]] = None,
        top_k: int = 5
    ) -> AsyncGenerator[str, None]:
        """
        Stream answer tokens using RAG
        """
        # Retrieve relevant chunks
        relevant_chunks = await self._retrieve_chunks(question, document_ids, top_k)
        
        if not relevant_chunks:
            yield "I couldn't find relevant information to answer this question."
            return
        
        # Stream answer generation
        if self.anthropic_client:
            context = "\n\n".join([
                f"[Document {c['doc_id']}, relevance: {c['score']:.2f}]\n{c['text']}"
                for c in relevant_chunks
            ])
            
            prompt = f"""Based on the following contract excerpts, answer the question.
Only use information from the provided context. If you cannot answer based on the context, say so.

Context:
{context}

Question: {question}

Answer:"""
            
            try:
                with self.anthropic_client.messages.stream(
                    model="claude-sonnet-4-20250514",
                    max_tokens=1024,
                    messages=[{"role": "user", "content": prompt}]
                ) as stream:
                    for text in stream.text_stream:
                        yield text
            except Exception as e:
                yield f"Error generating answer: {str(e)}"
        else:
            # Fallback: simple extraction
            answer = self._fallback_answer(question, relevant_chunks)
            for char in answer:
                yield char
    
    async def _retrieve_chunks(
        self,
        query: str,
        document_ids: Optional[List[str]],
        top_k: int
    ) -> List[dict]:
        """Retrieve most relevant chunks using semantic search"""
        # Encode query
        query_embedding = self.model.encode([query])[0]
        
        # Search across specified documents or all
        search_docs = document_ids if document_ids else list(self.document_chunks.keys())
        
        all_results = []
        
        for doc_id in search_docs:
            if doc_id not in self.document_embeddings:
                continue
            
            # Compute similarity
            doc_embeddings = self.document_embeddings[doc_id]
            similarities = np.dot(doc_embeddings, query_embedding)
            
            # Get top chunks for this doc
            top_indices = np.argsort(similarities)[-top_k:][::-1]
            
            for idx in top_indices:
                chunk = self.document_chunks[doc_id][idx]
                all_results.append({
                    "doc_id": doc_id,
                    "text": chunk["text"],
                    "char_start": chunk["char_start"],
                    "char_end": chunk["char_end"],
                    "score": float(similarities[idx])
                })
        
        # Sort by relevance across all docs
        all_results.sort(key=lambda x: x["score"], reverse=True)
        
        return all_results[:top_k]
    
    async def _generate_answer(self, question: str, chunks: List[dict]) -> str:
        """Generate answer using LLM or fallback"""
        if self.anthropic_client:
            context = "\n\n".join([
                f"[Source: Document {c['doc_id']}, Relevance: {c['score']:.2f}]\n{c['text']}"
                for c in chunks
            ])
            
            prompt = f"""You are a contract analysis assistant. Answer the question based ONLY on the provided contract excerpts.
If the information is not in the excerpts, say so clearly.

Contract Excerpts:
{context}

Question: {question}

Provide a clear, concise answer with specific references to the contract language when possible."""
            
            try:
                message = self.anthropic_client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=1024,
                    messages=[{"role": "user", "content": prompt}]
                )
                return message.content[0].text
            except Exception as e:
                print(f"Error calling Anthropic API: {e}")
                return self._fallback_answer(question, chunks)
        else:
            return self._fallback_answer(question, chunks)
    
    def _fallback_answer(self, question: str, chunks: List[dict]) -> str:
        """Simple keyword-based answer when LLM unavailable"""
        # Combine top chunks
        combined = "\n\n".join([c["text"][:300] for c in chunks[:3]])
        
        return f"Based on the contract documents, here are the most relevant sections:\n\n{combined}\n\n(Note: ANTHROPIC_API_KEY not configured for detailed analysis)"
    
    def _create_citations(self, chunks: List[dict]) -> List[dict]:
        """Create citation objects from chunks"""
        citations = []
        
        for chunk in chunks:
            # Extract snippet (first 150 chars)
            snippet = chunk["text"][:150].strip()
            if len(chunk["text"]) > 150:
                snippet += "..."
            
            citations.append({
                "document_id": chunk["doc_id"],
                "page": None,  # Would need page mapping
                "char_start": chunk["char_start"],
                "char_end": chunk["char_end"],
                "text_snippet": snippet,
                "relevance_score": chunk["score"]
            })
        
        return citations
    
    async def health_check(self) -> bool:
        """Check if RAG engine is healthy"""
        return self.model is not None