"""
PubMed API client for fetching research paper data.
"""

import logging
import time
import xml.etree.ElementTree as ET
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from urllib.parse import urlencode

import requests

from .models import Paper, Author
from .utils import classify_author_affiliation, extract_email_from_text, clean_affiliation_text


logger = logging.getLogger(__name__)


class PubMedAPIError(Exception):
    """Exception raised for PubMed API errors."""
    pass


class PubMedAPI:
    """Client for interacting with PubMed E-utilities API."""
    
    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    SEARCH_URL = BASE_URL + "esearch.fcgi"
    FETCH_URL = BASE_URL + "efetch.fcgi"
    
    def __init__(self, email: Optional[str] = None, api_key: Optional[str] = None) -> None:
        """
        Initialize PubMed API client.
        
        Args:
            email: Email address for API identification (recommended)
            api_key: API key for increased rate limits (optional)
        """
        self.email = email
        self.api_key = api_key
        self.session = requests.Session()
        self.rate_limit_delay = 0.34  # ~3 requests per second (NCBI recommendation)
        
    def _make_request(self, url: str, params: Dict[str, Any]) -> requests.Response:
        """
        Make HTTP request with proper rate limiting and error handling.
        
        Args:
            url: API endpoint URL
            params: Request parameters
            
        Returns:
            HTTP response object
            
        Raises:
            PubMedAPIError: If request fails
        """
        # Add common parameters
        if self.email:
            params['email'] = self.email
        if self.api_key:
            params['api_key'] = self.api_key
            
        # Rate limiting
        time.sleep(self.rate_limit_delay)
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            logger.debug(f"API request: {response.url}")
            
            return response
        
        except requests.exceptions.RequestException as e:
            logger.error(f"PubMed API request failed: {e}")
            raise PubMedAPIError(f"API request failed: {e}")
    
    def search_papers(self, query: str, max_results: int = 100) -> List[str]:
        """
        Search for papers using PubMed query.
        
        Args:
            query: PubMed search query
            max_results: Maximum number of results to return
            
        Returns:
            List of PubMed IDs
            
        Raises:
            PubMedAPIError: If search fails
        """
        params = {
            'db': 'pubmed',
            'term': query,
            'retmode': 'xml',
            'retmax': str(max_results),
            'usehistory': 'y'
        }
        
        logger.info(f"Searching PubMed for: {query}")
        
        response = self._make_request(self.SEARCH_URL, params)
        
        try:
            root = ET.fromstring(response.content)
            
            # Check for errors
            error_list = root.find('.//ErrorList')
            if error_list is not None:
                errors = [error.text for error in error_list.findall('.//PhraseNotFound') if error.text]
                if errors:
                    raise PubMedAPIError(f"Search query errors: {', '.join(errors)}")
            
            # Extract PubMed IDs
            id_list = root.find('.//IdList')
            if id_list is None:
                logger.warning("No results found for query")
                return []
            
            pubmed_ids = [id_elem.text for id_elem in id_list.findall('.//Id') if id_elem.text]
            
            logger.info(f"Found {len(pubmed_ids)} papers")
            return pubmed_ids
            
        except ET.ParseError as e:
            logger.error(f"Failed to parse search response: {e}")
            raise PubMedAPIError(f"Failed to parse search response: {e}")
    
    def fetch_paper_details(self, pubmed_ids: List[str]) -> List[Paper]:
        """
        Fetch detailed information for papers by PubMed ID.
        
        Args:
            pubmed_ids: List of PubMed IDs
            
        Returns:
            List of Paper objects
            
        Raises:
            PubMedAPIError: If fetch fails
        """
        if not pubmed_ids:
            return []
        
        # Process in batches to avoid URL length limits
        batch_size = 200
        all_papers = []
        
        for i in range(0, len(pubmed_ids), batch_size):
            batch_ids = pubmed_ids[i:i + batch_size]
            papers = self._fetch_batch(batch_ids)
            all_papers.extend(papers)
        
        return all_papers
    
    def _fetch_batch(self, pubmed_ids: List[str]) -> List[Paper]:
        """
        Fetch a batch of paper details.
        
        Args:
            pubmed_ids: List of PubMed IDs for batch
            
        Returns:
            List of Paper objects
        """
        params = {
            'db': 'pubmed',
            'id': ','.join(pubmed_ids),
            'retmode': 'xml',
            'rettype': 'abstract'
        }
        
        logger.debug(f"Fetching details for {len(pubmed_ids)} papers")
        
        response = self._make_request(self.FETCH_URL, params)
        
        try:
            root = ET.fromstring(response.content)
            papers = []
            
            for article in root.findall('.//PubmedArticle'):
                paper = self._parse_article(article)
                if paper:
                    papers.append(paper)
            
            logger.debug(f"Successfully parsed {len(papers)} papers")
            return papers
            
        except ET.ParseError as e:
            logger.error(f"Failed to parse fetch response: {e}")
            raise PubMedAPIError(f"Failed to parse fetch response: {e}")
    
    def _parse_article(self, article: ET.Element) -> Optional[Paper]:
        """
        Parse a single PubmedArticle XML element into a Paper object.
        
        Args:
            article: PubmedArticle XML element
            
        Returns:
            Paper object or None if parsing fails
        """
        try:
            # Extract PubMed ID
            pubmed_id_elem = article.find('.//PMID')
            if pubmed_id_elem is None or not pubmed_id_elem.text:
                logger.warning("Skipping article without PubMed ID")
                return None
            
            pubmed_id = pubmed_id_elem.text
            
            # Extract title
            title_elem = article.find('.//ArticleTitle')
            title = title_elem.text if title_elem is not None and title_elem.text else "Unknown Title"
            
            # Extract publication date
            pub_date = self._extract_publication_date(article)
            
            # Extract journal
            journal_elem = article.find('.//Journal/Title')
            journal = journal_elem.text if journal_elem is not None and journal_elem.text else None
            
            # Extract DOI
            doi = self._extract_doi(article)
            
            # Extract authors
            authors = self._extract_authors(article)
            
            paper = Paper(
                pubmed_id=pubmed_id,
                title=title,
                publication_date=pub_date,
                authors=authors,
                journal=journal,
                doi=doi
            )
            
            return paper
            
        except Exception as e:
            logger.warning(f"Failed to parse article: {e}")
            return None
    
    def _extract_publication_date(self, article: ET.Element) -> Optional[date]:
        """Extract publication date from article XML."""
        # Try different date fields
        date_paths = [
            './/PubDate',
            './/ArticleDate',
            './/PubMedPubDate[@PubStatus="pubmed"]'
        ]
        
        for path in date_paths:
            date_elem = article.find(path)
            if date_elem is not None:
                year_elem = date_elem.find('Year')
                month_elem = date_elem.find('Month')
                day_elem = date_elem.find('Day')
                
                if year_elem is not None and year_elem.text:
                    try:
                        year = int(year_elem.text)
                        month = int(month_elem.text) if month_elem is not None and month_elem.text else 1
                        day = int(day_elem.text) if day_elem is not None and day_elem.text else 1
                        
                        # Handle month names
                        if month_elem is not None and month_elem.text and not month_elem.text.isdigit():
                            month_map = {
                                'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
                                'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
                            }
                            month = month_map.get(month_elem.text[:3], 1)
                        
                        return date(year, month, day)
                        
                    except (ValueError, TypeError):
                        continue
        
        return None
    
    def _extract_doi(self, article: ET.Element) -> Optional[str]:
        """Extract DOI from article XML."""
        # Look for DOI in article IDs
        for article_id in article.findall('.//ArticleId'):
            id_type = article_id.get('IdType', '')
            if id_type.lower() == 'doi' and article_id.text:
                return article_id.text
        
        return None
    
    def _extract_authors(self, article: ET.Element) -> List[Author]:
        """Extract authors from article XML."""
        authors = []
        
        author_list = article.find('.//AuthorList')
        if author_list is None:
            return authors
        
        for author_elem in author_list.findall('.//Author'):
            author = self._parse_author(author_elem)
            if author:
                authors.append(author)
        
        # Try to identify corresponding author
        self._identify_corresponding_author(authors, article)
        
        return authors
    
    def _parse_author(self, author_elem: ET.Element) -> Optional[Author]:
        """Parse a single Author XML element."""
        try:
            # Extract name components
            last_name_elem = author_elem.find('LastName')
            first_name_elem = author_elem.find('ForeName')
            initials_elem = author_elem.find('Initials')
            
            last_name = last_name_elem.text if last_name_elem is not None and last_name_elem.text else "Unknown"
            first_name = first_name_elem.text if first_name_elem is not None and first_name_elem.text else None
            initials = initials_elem.text if initials_elem is not None and initials_elem.text else None
            
            # Extract affiliation
            affiliation = None
            affiliation_elem = author_elem.find('.//Affiliation')
            if affiliation_elem is not None and affiliation_elem.text:
                affiliation = clean_affiliation_text(affiliation_elem.text)
            
            # Try to extract email from affiliation
            email = extract_email_from_text(affiliation) if affiliation else None
            
            # Classify if non-academic
            is_non_academic = classify_author_affiliation(affiliation, email)
            
            author = Author(
                first_name=first_name,
                last_name=last_name,
                initials=initials,
                affiliation=affiliation,
                email=email,
                is_non_academic=is_non_academic
            )
            
            return author
            
        except Exception as e:
            logger.warning(f"Failed to parse author: {e}")
            return None
    
    def _identify_corresponding_author(self, authors: List[Author], article: ET.Element) -> None:
        """Try to identify the corresponding author from available information."""
        # Look for correspondence information in the article
        
        # Check for explicit corresponding author information
        for grant in article.findall('.//Grant'):
            # Sometimes correspondence info is in grants or other sections
            pass
        
        # Check author affiliations for email addresses
        for author in authors:
            if author.email:
                author.is_corresponding = True
                break
        
        # If no email found, mark first author as corresponding (common convention)
        if authors and not any(author.is_corresponding for author in authors):
            authors[0].is_corresponding = True
