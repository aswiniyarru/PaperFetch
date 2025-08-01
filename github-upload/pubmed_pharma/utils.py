"""
Utility functions for identifying non-academic authors and institutions.
"""

import re
from typing import Set, Optional


# Academic email domains (common ones)
ACADEMIC_DOMAINS: Set[str] = {
    ".edu", ".ac.", ".edu.", ".gov", ".nih.gov", ".cdc.gov",
    "university", "college", "institute", "school"
}

# Academic institution keywords
ACADEMIC_KEYWORDS: Set[str] = {
    "university", "college", "institute", "school", "hospital",
    "medical center", "research center", "laboratory", "lab",
    "department", "faculty", "academy", "foundation"
}

# Pharmaceutical/biotech company keywords
PHARMA_KEYWORDS: Set[str] = {
    "pharmaceutical", "pharma", "biotech", "biotechnology", "biopharmaceutical",
    "therapeutics", "sciences", "corporation", "corp", "inc", "ltd", "llc",
    "company", "co.", "group", "limited", "ag", "gmbh", "sa"
}

# Known pharmaceutical companies (subset)
KNOWN_PHARMA_COMPANIES: Set[str] = {
    "pfizer", "novartis", "roche", "merck", "bristol myers squibb", "abbvie",
    "johnson & johnson", "gilead", "amgen", "biogen", "regeneron", "vertex",
    "moderna", "biontech", "astrazeneca", "glaxosmithkline", "gsk", "sanofi",
    "takeda", "boehringer ingelheim", "eli lilly", "celgene", "alexion"
}


def is_academic_email(email: str) -> bool:
    """
    Check if an email address belongs to an academic institution.
    
    Args:
        email: Email address to check
        
    Returns:
        True if email appears to be from academic institution
    """
    if not email:
        return False
    
    email_lower = email.lower()
    
    # Check for academic domains
    for domain in ACADEMIC_DOMAINS:
        if domain in email_lower:
            return True
    
    return False


def is_academic_affiliation(affiliation: str) -> bool:
    """
    Check if an affiliation appears to be academic.
    
    Args:
        affiliation: Institution affiliation string
        
    Returns:
        True if affiliation appears to be academic
    """
    if not affiliation:
        return False
    
    affiliation_lower = affiliation.lower()
    
    # Check for academic keywords
    for keyword in ACADEMIC_KEYWORDS:
        if keyword in affiliation_lower:
            return True
    
    return False


def is_pharma_affiliation(affiliation: str) -> bool:
    """
    Check if an affiliation appears to be pharmaceutical/biotech company.
    
    Args:
        affiliation: Institution affiliation string
        
    Returns:
        True if affiliation appears to be pharma/biotech company
    """
    if not affiliation:
        return False
    
    affiliation_lower = affiliation.lower()
    
    # Check for known pharmaceutical companies
    for company in KNOWN_PHARMA_COMPANIES:
        if company in affiliation_lower:
            return True
    
    # Check for pharmaceutical keywords
    for keyword in PHARMA_KEYWORDS:
        if keyword in affiliation_lower:
            return True
    
    return False


def classify_author_affiliation(affiliation: Optional[str], email: Optional[str]) -> bool:
    """
    Classify if an author is non-academic based on affiliation and email.
    
    Args:
        affiliation: Author's institutional affiliation
        email: Author's email address
        
    Returns:
        True if author appears to be non-academic (pharma/biotech)
    """
    if not affiliation and not email:
        return False
    
    # If we have email, check if it's academic
    if email and is_academic_email(email):
        return False
    
    # If we have affiliation, check if it's academic or pharma
    if affiliation:
        if is_academic_affiliation(affiliation):
            return False
        if is_pharma_affiliation(affiliation):
            return True
    
    # If email is clearly non-academic (e.g., company domain)
    if email and not is_academic_email(email):
        # Additional check for common company email patterns
        email_lower = email.lower()
        if any(keyword in email_lower for keyword in PHARMA_KEYWORDS):
            return True
        # Check for corporate email patterns
        if re.search(r'\.(com|biz|net|co\.)$', email_lower):
            return True
    
    return False


def extract_email_from_text(text: str) -> Optional[str]:
    """
    Extract email address from text using regex.
    
    Args:
        text: Text that may contain email address
        
    Returns:
        Email address if found, None otherwise
    """
    if not text:
        return None
    
    # Email regex pattern
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    match = re.search(email_pattern, text)
    
    return match.group(0) if match else None


def clean_affiliation_text(affiliation: str) -> str:
    """
    Clean and normalize affiliation text.
    
    Args:
        affiliation: Raw affiliation text
        
    Returns:
        Cleaned affiliation text
    """
    if not affiliation:
        return ""
    
    # Remove extra whitespace and normalize
    cleaned = re.sub(r'\s+', ' ', affiliation.strip())
    
    # Remove common email artifacts
    cleaned = re.sub(r'\s*Electronic address:.*$', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s*E-?mail:.*$', '', cleaned, flags=re.IGNORECASE)
    
    return cleaned.strip()
