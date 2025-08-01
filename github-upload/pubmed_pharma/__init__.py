"""
PubMed Pharma Research Tool

A Python package for fetching research papers from PubMed and identifying
those with pharmaceutical/biotech company authors.
"""

from .api import PubMedAPI
from .processor import PaperProcessor
from .models import Paper, Author, SearchResult

__version__ = "0.1.0"
__all__ = ["PubMedAPI", "PaperProcessor", "Paper", "Author", "SearchResult"]
