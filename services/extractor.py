"""
Contract Field Extraction Service
Uses regex patterns and NLP to extract structured fields
"""
import re
from typing import Dict, List, Any, Optional
from datetime import datetime


class ContractExtractor:
    """Extracts structured fields from contract text"""
    
    def __init__(self):
        # Common date patterns
        self.date_patterns = [
            r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b',
            r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b',
            r'\b\d{1,2}\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b'
        ]
        
        # Currency patterns
        self.currency_pattern = r'\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)|(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:USD|EUR|GBP|dollars?)'
    
    async def extract_contract_fields(self, content: str, metadata: Dict) -> Dict[str, Any]:
        """
        Extract all structured fields from contract
        
        Returns dict with parties, dates, terms, clauses, etc.
        """
        return {
            "parties": self._extract_parties(content),
            "effective_date": self._extract_effective_date(content),
            "term": self._extract_term(content),
            "governing_law": self._extract_governing_law(content),
            "payment_terms": self._extract_payment_terms(content),
            "termination": self._extract_termination(content),
            "auto_renewal": self._extract_auto_renewal(content),
            "confidentiality": self._extract_confidentiality(content),
            "indemnity": self._extract_indemnity(content),
            "liability_cap": self._extract_liability_cap(content),
            "signatories": self._extract_signatories(content)
        }
    
    def _extract_parties(self, content: str) -> List[Dict[str, str]]:
        """Extract contract parties"""
        parties = []
        
        # Pattern: "between [Party A] and [Party B]"
        between_pattern = r'between\s+([^,\n]+?)\s+(?:and|&)\s+([^,\n]+?)(?:\s*\(|,|\.|;)'
        matches = re.finditer(between_pattern, content, re.IGNORECASE)
        
        for match in matches:
            party1 = match.group(1).strip()
            party2 = match.group(2).strip()
            
            if len(party1) < 100:  # Sanity check
                parties.append({"name": party1, "role": "party"})
            if len(party2) < 100:
                parties.append({"name": party2, "role": "party"})
        
        # Pattern: "This Agreement is entered into by and between"
        party_pattern = r'(?:entered into|made|executed)\s+(?:by and )?between\s+([^,\n]+?)(?:,|\s+\()'
        matches = re.finditer(party_pattern, content, re.IGNORECASE)
        
        for match in matches:
            party = match.group(1).strip()
            if len(party) < 100 and not any(p["name"] == party for p in parties):
                parties.append({"name": party, "role": "party"})
        
        return parties[:10]  # Limit results
    
    def _extract_effective_date(self, content: str) -> Optional[str]:
        """Extract effective date"""
        patterns = [
            r'effective\s+(?:as of\s+)?([A-Za-z]+\s+\d{1,2},?\s+\d{4})',
            r'dated\s+(?:as of\s+)?([A-Za-z]+\s+\d{1,2},?\s+\d{4})',
            r'effective date[:\s]+([A-Za-z]+\s+\d{1,2},?\s+\d{4})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_term(self, content: str) -> Optional[str]:
        """Extract contract term/duration"""
        patterns = [
            r'term\s+of\s+(?:this\s+agreement\s+(?:is|shall be)\s+)?([^.\n]+?)(?:\.|,|;)',
            r'(?:for\s+a\s+(?:period|term)\s+of\s+)(\d+\s+(?:year|month|day)s?)',
            r'commencing\s+on\s+[^.]+\s+and\s+(?:ending|expiring|continuing)\s+([^.\n]+?)\.'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                term = match.group(1).strip()
                if len(term) < 200:
                    return term
        
        return None
    
    def _extract_governing_law(self, content: str) -> Optional[str]:
        """Extract governing law/jurisdiction"""
        patterns = [
            r'governed by\s+(?:the\s+)?laws\s+of\s+([^,.\n]+?)(?:\.|,|;)',
            r'jurisdiction\s+of\s+([^,.\n]+?)(?:\.|,|;)',
            r'laws\s+of\s+(?:the\s+)?([^,.\n]+?)\s+(?:shall\s+)?govern'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                law = match.group(1).strip()
                if len(law) < 100:
                    return law
        
        return None
    
    def _extract_payment_terms(self, content: str) -> Optional[str]:
        """Extract payment terms"""
        payment_section = re.search(
            r'payment[s]?\s*(?:terms)?[:\s]+([^.\n]{20,300})',
            content,
            re.IGNORECASE
        )
        
        if payment_section:
            return payment_section.group(1).strip()
        
        # Look for specific payment mentions
        payment_pattern = re.search(
            r'(?:shall\s+pay|payment\s+of|fee\s+of)\s+([^.\n]{10,200})',
            content,
            re.IGNORECASE
        )
        
        if payment_pattern:
            return payment_pattern.group(1).strip()
        
        return None
    
    def _extract_termination(self, content: str) -> Optional[str]:
        """Extract termination clause"""
        patterns = [
            r'termination[:\s]+([^.\n]{30,400})',
            r'(?:either party may|party may)\s+terminate\s+([^.\n]{20,300})',
            r'this\s+agreement\s+may\s+be\s+terminated\s+([^.\n]{20,300})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_auto_renewal(self, content: str) -> Optional[str]:
        """Extract auto-renewal clause"""
        renewal_pattern = re.search(
            r'(?:auto(?:matic)?(?:ally)?\s+)?renew[a-z]*\s+([^.\n]{20,300})',
            content,
            re.IGNORECASE
        )
        
        if renewal_pattern:
            return renewal_pattern.group(0).strip()
        
        return None
    
    def _extract_confidentiality(self, content: str) -> Optional[str]:
        """Extract confidentiality clause"""
        conf_pattern = re.search(
            r'confidential(?:ity)?[:\s]+([^.\n]{30,400})',
            content,
            re.IGNORECASE
        )
        
        if conf_pattern:
            return conf_pattern.group(1).strip()
        
        return None
    
    def _extract_indemnity(self, content: str) -> Optional[str]:
        """Extract indemnification clause"""
        indem_pattern = re.search(
            r'indemni(?:ty|fication|fy)[:\s]+([^.\n]{30,400})',
            content,
            re.IGNORECASE
        )
        
        if indem_pattern:
            return indem_pattern.group(1).strip()
        
        return None
    
    def _extract_liability_cap(self, content: str) -> Optional[Dict[str, Any]]:
        """Extract liability cap"""
        # Look for liability limitations
        liability_pattern = re.search(
            r'(?:liability|damages)\s+(?:shall\s+)?(?:not\s+)?(?:exceed|limited to)\s+([^\n.]{10,200})',
            content,
            re.IGNORECASE
        )
        
        if not liability_pattern:
            return None
        
        text = liability_pattern.group(1)
        
        # Extract amount
        amount_match = re.search(self.currency_pattern, text)
        amount = None
        currency = "USD"
        
        if amount_match:
            amount_str = amount_match.group(1) or amount_match.group(2)
            amount = float(amount_str.replace(',', '').replace('$', ''))
            
            if 'EUR' in text.upper():
                currency = "EUR"
            elif 'GBP' in text.upper():
                currency = "GBP"
        
        return {
            "amount": amount,
            "currency": currency,
            "description": text.strip()
        }
    
    def _extract_signatories(self, content: str) -> List[Dict[str, str]]:
        """Extract signatories"""
        signatories = []
        
        # Pattern: "By: ___ Name: ___ Title: ___"
        sig_pattern = r'(?:By|Signature)[:\s]*_+\s*(?:Name|Print Name)[:\s]*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\s*(?:Title|Position)[:\s]*([^\n]{3,50})'
        
        matches = re.finditer(sig_pattern, content, re.IGNORECASE)
        for match in matches:
            signatories.append({
                "name": match.group(1).strip(),
                "title": match.group(2).strip()
            })
        
        return signatories[:10]