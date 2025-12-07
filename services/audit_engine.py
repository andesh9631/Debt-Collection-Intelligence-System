"""
Contract Audit Engine
Detects risky clauses and provides risk assessment
"""
import re
from typing import List, Dict, Optional, Any


class AuditEngine:
    """Detects risky contract clauses"""
    
    def __init__(self):
        self.audit_rules = self._initialize_rules()
    
    def _initialize_rules(self) -> List[Dict]:
        """Define audit rules for risky clauses"""
        return [
            {
                "id": "auto_renewal_short_notice",
                "name": "Auto-Renewal with Short Notice",
                "severity": "high",
                "patterns": [
                    r'(?:auto(?:matic)?(?:ally)?\s+)?renew[a-z]*.*?(?:unless|without).*?(?:notice|notification)',
                    r'renew[a-z]*\s+(?:automatically|for).*?(?:\d+\s*days?)',
                ],
                "description": "Contract auto-renews with insufficient notice period (< 30 days)",
                "check_func": self._check_auto_renewal_notice,
                "recommendation": "Negotiate for 60-90 day notice period for non-renewal"
            },
            {
                "id": "unlimited_liability",
                "name": "Unlimited Liability",
                "severity": "high",
                "patterns": [
                    r'unlimited\s+liability',
                    r'liability.*?not.*?(?:limited|capped|restricted)',
                    r'(?:all|any)\s+damages.*?(?:arising|resulting)',
                ],
                "description": "Liability is not capped, exposing party to unlimited damages",
                "check_func": self._check_unlimited_liability,
                "recommendation": "Negotiate a liability cap tied to contract value (e.g., 12 months fees)"
            },
            {
                "id": "broad_indemnity",
                "name": "Broad Indemnification",
                "severity": "medium",
                "patterns": [
                    r'indemni(?:fy|fication).*?(?:from|against)\s+(?:any|all)',
                    r'hold\s+harmless.*?(?:any|all)',
                    r'indemni[a-z]*.*?third.party',
                ],
                "description": "Indemnification clause is overly broad, covering all claims",
                "check_func": self._check_broad_indemnity,
                "recommendation": "Limit indemnity to claims arising from specific breaches or negligence"
            },
            {
                "id": "unilateral_changes",
                "name": "Unilateral Modification Rights",
                "severity": "medium",
                "patterns": [
                    r'(?:may|reserves?\s+the\s+right\s+to)\s+(?:modify|change|amend|update).*?(?:at\s+any\s+time|without\s+notice)',
                    r'(?:sole|absolute)\s+discretion.*?(?:modify|change|amend)',
                ],
                "description": "One party can change terms unilaterally without consent",
                "check_func": None,
                "recommendation": "Require mutual consent or reasonable notice for material changes"
            },
            {
                "id": "perpetual_confidentiality",
                "name": "Perpetual Confidentiality",
                "severity": "low",
                "patterns": [
                    r'confidential.*?(?:perpetual|indefinite|in\s+perpetuity)',
                    r'confidential.*?(?:survive.*?termination|survive.*?expiration)',
                ],
                "description": "Confidentiality obligations extend indefinitely",
                "check_func": None,
                "recommendation": "Limit confidentiality period to 3-5 years post-termination"
            },
            {
                "id": "no_termination_convenience",
                "name": "No Termination for Convenience",
                "severity": "medium",
                "patterns": [
                    r'may\s+only\s+be\s+terminated.*?(?:for\s+cause|upon\s+breach)',
                    r'no.*?termination.*?(?:for\s+convenience|without\s+cause)',
                ],
                "description": "Contract cannot be terminated without cause",
                "check_func": self._check_termination_rights,
                "recommendation": "Add termination for convenience with reasonable notice (60-90 days)"
            },
            {
                "id": "broad_warranty_disclaimer",
                "name": "Broad Warranty Disclaimer",
                "severity": "medium",
                "patterns": [
                    r'(?:as\s+is|as-is).*?without.*?warrant(?:y|ies)',
                    r'disclaim[a-z]*.*?(?:all|any).*?warrant(?:y|ies)',
                    r'no.*?warrant(?:y|ies).*?(?:express|implied|merchantability)',
                ],
                "description": "Broad disclaimer of warranties including merchantability",
                "check_func": None,
                "recommendation": "Negotiate for basic quality and performance warranties"
            },
            {
                "id": "venue_unfavorable",
                "name": "Unfavorable Venue",
                "severity": "low",
                "patterns": [
                    r'(?:venue|jurisdiction).*?(?:exclusively|solely).*?(?:in|of)',
                ],
                "description": "Dispute resolution venue may be inconvenient or unfavorable",
                "check_func": None,
                "recommendation": "Negotiate for neutral venue or home jurisdiction"
            },
            {
                "id": "assignment_asymmetry",
                "name": "Asymmetric Assignment Rights",
                "severity": "medium",
                "patterns": [
                    r'(?:may|shall)\s+(?:not\s+)?assign.*?without.*?consent',
                    r'freely\s+assign',
                ],
                "description": "Assignment rights are asymmetric between parties",
                "check_func": self._check_assignment_asymmetry,
                "recommendation": "Make assignment rights mutual or allow assignment to affiliates"
            },
        ]
    
    async def audit_contract(
        self,
        content: str,
        extraction: Optional[Dict],
        metadata: Dict
    ) -> List[Dict[str, Any]]:
        """
        Run all audit rules on contract
        
        Returns list of findings
        """
        findings = []
        content_lower = content.lower()
        
        for rule in self.audit_rules:
            # Check patterns
            matches = []
            for pattern in rule["patterns"]:
                for match in re.finditer(pattern, content_lower, re.IGNORECASE):
                    matches.append({
                        "start": match.start(),
                        "end": match.end(),
                        "text": content[match.start():match.end()]
                    })
            
            if matches:
                # Run additional check function if defined
                if rule.get("check_func"):
                    additional_findings = rule["check_func"](content, extraction, matches)
                    findings.extend(additional_findings)
                else:
                    # Create finding from pattern match
                    for match in matches[:3]:  # Limit to first 3 matches
                        findings.append({
                            "issue_type": rule["id"],
                            "severity": rule["severity"],
                            "title": rule["name"],
                            "description": rule["description"],
                            "evidence": match["text"][:200],
                            "char_start": match["start"],
                            "char_end": match["end"],
                            "recommendation": rule["recommendation"]
                        })
        
        return findings
    
    def _check_auto_renewal_notice(self, content: str, extraction: Optional[Dict], matches: List) -> List[Dict]:
        """Check if auto-renewal has sufficient notice period"""
        findings = []
        
        for match in matches[:2]:
            text = content[match["start"]:match["end"]+200]
            
            # Look for notice period
            notice_match = re.search(r'(\d+)\s*days?', text, re.IGNORECASE)
            
            if notice_match:
                days = int(notice_match.group(1))
                if days < 30:
                    findings.append({
                        "issue_type": "auto_renewal_short_notice",
                        "severity": "high",
                        "title": "Auto-Renewal with Insufficient Notice",
                        "description": f"Contract auto-renews with only {days} days notice (< 30 days recommended)",
                        "evidence": text[:200],
                        "char_start": match["start"],
                        "char_end": match["end"],
                        "recommendation": "Negotiate for 60-90 day notice period"
                    })
            else:
                # No specific period mentioned - assume risky
                findings.append({
                    "issue_type": "auto_renewal_short_notice",
                    "severity": "high",
                    "title": "Auto-Renewal Notice Period Unclear",
                    "description": "Auto-renewal clause does not specify clear notice period",
                    "evidence": text[:200],
                    "char_start": match["start"],
                    "char_end": match["end"],
                    "recommendation": "Clarify and negotiate for 60-90 day notice period"
                })
        
        return findings
    
    def _check_unlimited_liability(self, content: str, extraction: Optional[Dict], matches: List) -> List[Dict]:
        """Check if liability is properly capped"""
        findings = []
        
        # Check extraction for liability cap
        has_cap = False
        if extraction and extraction.get("liability_cap"):
            cap = extraction["liability_cap"]
            if cap.get("amount"):
                has_cap = True
        
        if not has_cap and matches:
            match = matches[0]
            text = content[match["start"]:match["end"]+200]
            
            findings.append({
                "issue_type": "unlimited_liability",
                "severity": "high",
                "title": "Unlimited Liability Exposure",
                "description": "No liability cap found - party exposed to unlimited damages",
                "evidence": text[:200],
                "char_start": match["start"],
                "char_end": match["end"],
                "recommendation": "Negotiate a liability cap (typically 12 months of fees or contract value)"
            })
        
        return findings
    
    def _check_broad_indemnity(self, content: str, extraction: Optional[Dict], matches: List) -> List[Dict]:
        """Check if indemnity is too broad"""
        findings = []
        
        for match in matches[:2]:
            text = content[match["start"]:match["end"]+300]
            
            # Check for limiting language
            has_limits = any(term in text.lower() for term in [
                'arising from', 'caused by', 'resulting from', 'breach of',
                'negligence', 'willful misconduct'
            ])
            
            if not has_limits:
                findings.append({
                    "issue_type": "broad_indemnity",
                    "severity": "medium",
                    "title": "Overly Broad Indemnification",
                    "description": "Indemnity clause lacks limiting language (e.g., 'arising from breach')",
                    "evidence": text[:200],
                    "char_start": match["start"],
                    "char_end": match["end"],
                    "recommendation": "Limit indemnity to claims arising from specific breaches or negligence"
                })
        
        return findings
    
    def _check_termination_rights(self, content: str, extraction: Optional[Dict], matches: List) -> List[Dict]:
        """Check termination rights"""
        findings = []
        
        # Look for termination for convenience
        has_convenience = bool(re.search(
            r'terminat[a-z]*.*?(?:for\s+convenience|without\s+cause|any\s+reason)',
            content,
            re.IGNORECASE
        ))
        
        if not has_convenience and matches:
            match = matches[0]
            text = content[match["start"]:match["end"]+200]
            
            findings.append({
                "issue_type": "no_termination_convenience",
                "severity": "medium",
                "title": "No Termination for Convenience",
                "description": "Contract lacks termination for convenience clause",
                "evidence": text[:200],
                "char_start": match["start"],
                "char_end": match["end"],
                "recommendation": "Add termination for convenience with 60-90 day notice"
            })
        
        return findings
    
    def _check_assignment_asymmetry(self, content: str, extraction: Optional[Dict], matches: List) -> List[Dict]:
        """Check for asymmetric assignment rights"""
        findings = []
        
        # This would require more sophisticated analysis
        # For now, flag if assignment is mentioned
        if matches:
            match = matches[0]
            text = content[match["start"]:match["end"]+200]
            
            findings.append({
                "issue_type": "assignment_asymmetry",
                "severity": "low",
                "title": "Review Assignment Rights",
                "description": "Assignment clause may create asymmetric rights",
                "evidence": text[:200],
                "char_start": match["start"],
                "char_end": match["end"],
                "recommendation": "Review to ensure assignment rights are balanced"
            })
        
        return findings
    
    def calculate_risk_score(self, findings: List[Dict]) -> float:
        """
        Calculate overall risk score (0-100)
        
        Higher score = higher risk
        """
        if not findings:
            return 0.0
        
        severity_weights = {
            "high": 30,
            "medium": 15,
            "low": 5
        }
        
        total_score = sum(severity_weights.get(f["severity"], 10) for f in findings)
        
        # Cap at 100
        return min(total_score, 100.0)