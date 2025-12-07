"""
PDF Processing Service
Extracts text and metadata from PDF files
"""
import re
from typing import Tuple, Dict, Any, Optional
from io import BytesIO
import PyPDF2


class PDFProcessor:
    """Handles PDF text extraction and metadata"""
    
    async def process_pdf(self, content: bytes, filename: str) -> Tuple[str, Dict[str, Any]]:
        """
        Extract text and metadata from PDF
        
        Args:
            content: PDF file bytes
            filename: Original filename
            
        Returns:
            (extracted_text, metadata)
        """
        try:
            pdf_file = BytesIO(content)
            reader = PyPDF2.PdfReader(pdf_file)
            
            # Extract metadata
            metadata = {
                "filename": filename,
                "pages": len(reader.pages),
                "size_bytes": len(content)
            }
            
            # Try to extract PDF metadata
            if reader.metadata:
                metadata.update({
                    "title": reader.metadata.get("/Title", ""),
                    "author": reader.metadata.get("/Author", ""),
                    "subject": reader.metadata.get("/Subject", ""),
                    "creator": reader.metadata.get("/Creator", ""),
                    "producer": reader.metadata.get("/Producer", ""),
                    "creation_date": reader.metadata.get("/CreationDate", "")
                })
            
            # Extract text from all pages
            full_text = ""
            page_texts = []
            
            for page_num, page in enumerate(reader.pages):
                try:
                    text = page.extract_text()
                    page_texts.append({
                        "page": page_num + 1,
                        "text": text,
                        "char_start": len(full_text),
                        "char_end": len(full_text) + len(text)
                    })
                    full_text += f"\n--- PAGE {page_num + 1} ---\n{text}\n"
                except Exception as e:
                    print(f"Error extracting page {page_num + 1}: {e}")
                    continue
            
            # Store page mapping in metadata
            metadata["page_mapping"] = page_texts
            
            # Clean text
            full_text = self._clean_text(full_text)
            
            return full_text, metadata
            
        except Exception as e:
            raise Exception(f"Failed to process PDF {filename}: {str(e)}")
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove null bytes
        text = text.replace('\x00', '')
        # Normalize line breaks
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        return text.strip()
    
    def get_page_for_position(self, metadata: Dict, char_pos: int) -> Optional[int]:
        """Get page number for character position"""
        page_mapping = metadata.get("page_mapping", [])
        for page_info in page_mapping:
            if page_info["char_start"] <= char_pos <= page_info["char_end"]:
                return page_info["page"]
        return None