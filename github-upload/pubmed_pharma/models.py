"""
Data models for PubMed research paper information.
"""

from dataclasses import dataclass
from datetime import date
from typing import List, Optional


@dataclass
class Author:
    """Represents an author of a research paper."""
    
    first_name: Optional[str]
    last_name: str
    initials: Optional[str]
    affiliation: Optional[str]
    email: Optional[str] = None
    is_corresponding: bool = False
    is_non_academic: bool = False


@dataclass
class Paper:
    """Represents a research paper from PubMed."""
    
    pubmed_id: str
    title: str
    publication_date: Optional[date]
    authors: List[Author]
    journal: Optional[str] = None
    doi: Optional[str] = None
    
    @property
    def non_academic_authors(self) -> List[Author]:
        """Returns list of non-academic authors."""
        return [author for author in self.authors if author.is_non_academic]
    
    @property
    def company_affiliations(self) -> List[str]:
        """Returns list of unique company affiliations."""
        affiliations = []
        for author in self.non_academic_authors:
            if author.affiliation:
                affiliations.append(author.affiliation)
        return list(set(affiliations))
    
    @property
    def corresponding_author_email(self) -> Optional[str]:
        """Returns email of corresponding author if available."""
        for author in self.authors:
            if author.is_corresponding and author.email:
                return author.email
        return None


@dataclass
class SearchResult:
    """Represents the result of a PubMed search."""
    
    query: str
    total_count: int
    papers: List[Paper]
    filtered_count: int = 0
    
    def __post_init__(self) -> None:
        """Calculate filtered count after initialization."""
        self.filtered_count = len([p for p in self.papers if p.non_academic_authors])
