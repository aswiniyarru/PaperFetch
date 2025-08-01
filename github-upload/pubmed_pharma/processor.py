"""
Data processor for filtering and organizing PubMed research papers.
"""

import csv
import logging
from io import StringIO
from typing import List, Dict, Any, Optional

from .models import Paper, SearchResult


logger = logging.getLogger(__name__)


class PaperProcessor:
    """Processes and filters research papers based on criteria."""
    
    def __init__(self) -> None:
        """Initialize the paper processor."""
        pass
    
    def filter_papers_with_pharma_authors(self, papers: List[Paper]) -> List[Paper]:
        """
        Filter papers to include only those with at least one non-academic author.
        
        Args:
            papers: List of Paper objects to filter
            
        Returns:
            List of filtered Paper objects
        """
        filtered_papers = []
        
        for paper in papers:
            if paper.non_academic_authors:
                logger.debug(f"Paper {paper.pubmed_id} has {len(paper.non_academic_authors)} non-academic authors")
                filtered_papers.append(paper)
        
        logger.info(f"Filtered {len(filtered_papers)} papers with pharma/biotech authors from {len(papers)} total")
        return filtered_papers
    
    def create_search_result(self, query: str, papers: List[Paper]) -> SearchResult:
        """
        Create a SearchResult object from papers.
        
        Args:
            query: Original search query
            papers: List of Paper objects
            
        Returns:
            SearchResult object
        """
        filtered_papers = self.filter_papers_with_pharma_authors(papers)
        
        return SearchResult(
            query=query,
            total_count=len(papers),
            papers=filtered_papers,
            filtered_count=len(filtered_papers)
        )
    
    def papers_to_csv_data(self, papers: List[Paper]) -> List[Dict[str, Any]]:
        """
        Convert papers to CSV-ready data format.
        
        Args:
            papers: List of Paper objects
            
        Returns:
            List of dictionaries representing CSV rows
        """
        csv_data = []
        
        for paper in papers:
            # Format non-academic authors
            non_academic_authors = []
            for author in paper.non_academic_authors:
                name_parts = []
                if author.first_name:
                    name_parts.append(author.first_name)
                if author.last_name:
                    name_parts.append(author.last_name)
                elif author.initials:
                    name_parts.append(author.initials)
                
                if name_parts:
                    non_academic_authors.append(" ".join(name_parts))
            
            # Format company affiliations
            company_affiliations = paper.company_affiliations
            
            # Format publication date
            pub_date_str = paper.publication_date.strftime("%Y-%m-%d") if paper.publication_date else ""
            
            row = {
                "PubmedID": paper.pubmed_id,
                "Title": paper.title,
                "Publication Date": pub_date_str,
                "Non-academic Author(s)": "; ".join(non_academic_authors),
                "Company Affiliation(s)": "; ".join(company_affiliations),
                "Corresponding Author Email": paper.corresponding_author_email or ""
            }
            
            csv_data.append(row)
        
        return csv_data
    
    def export_to_csv(self, papers: List[Paper], filename: Optional[str] = None) -> str:
        """
        Export papers to CSV format.
        
        Args:
            papers: List of Paper objects to export
            filename: Optional filename to save CSV (if None, returns CSV string)
            
        Returns:
            CSV content as string
        """
        csv_data = self.papers_to_csv_data(papers)
        
        if not csv_data:
            logger.warning("No papers to export")
            return ""
        
        # Define column order
        columns = [
            "PubmedID",
            "Title", 
            "Publication Date",
            "Non-academic Author(s)",
            "Company Affiliation(s)",
            "Corresponding Author Email"
        ]
        
        # Create CSV content
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        writer.writerows(csv_data)
        
        csv_content = output.getvalue()
        output.close()
        
        # Save to file if filename provided
        if filename:
            try:
                with open(filename, 'w', newline='', encoding='utf-8') as f:
                    f.write(csv_content)
                logger.info(f"Exported {len(csv_data)} papers to {filename}")
            except IOError as e:
                logger.error(f"Failed to write CSV file {filename}: {e}")
                raise
        
        return csv_content
    
    def export_to_dict_list(self, papers: List[Paper]) -> List[Dict[str, Any]]:
        """
        Export papers to list of dictionaries.
        
        Args:
            papers: List of Paper objects to export
            
        Returns:
            List of dictionaries representing paper data
        """
        return self.papers_to_csv_data(papers)
    
    def print_summary(self, result: SearchResult) -> None:
        """
        Print summary of search results.
        
        Args:
            result: SearchResult object to summarize
        """
        print(f"\nSearch Query: {result.query}")
        print(f"Total papers found: {result.total_count}")
        print(f"Papers with pharma/biotech authors: {result.filtered_count}")
        
        if result.filtered_count > 0:
            print(f"Filtered papers: {result.filtered_count / result.total_count * 100:.1f}% of total")
            
            # Show some statistics
            company_count = {}
            for paper in result.papers:
                for affiliation in paper.company_affiliations:
                    company_count[affiliation] = company_count.get(affiliation, 0) + 1
            
            if company_count:
                print(f"\nTop company affiliations:")
                sorted_companies = sorted(company_count.items(), key=lambda x: x[1], reverse=True)
                for company, count in sorted_companies[:5]:
                    print(f"  {company}: {count} papers")
        
        print()
    
    def validate_papers(self, papers: List[Paper]) -> List[str]:
        """
        Validate paper data and return list of validation errors.
        
        Args:
            papers: List of Paper objects to validate
            
        Returns:
            List of validation error messages
        """
        errors = []
        
        for i, paper in enumerate(papers):
            if not paper.pubmed_id:
                errors.append(f"Paper {i}: Missing PubMed ID")
            
            if not paper.title or paper.title.strip() == "":
                errors.append(f"Paper {paper.pubmed_id}: Missing or empty title")
            
            if not paper.authors:
                errors.append(f"Paper {paper.pubmed_id}: No authors found")
            
            # Check for non-academic authors without affiliations
            for j, author in enumerate(paper.authors):
                if author.is_non_academic and not author.affiliation:
                    errors.append(f"Paper {paper.pubmed_id}, Author {j}: "
                                f"Marked as non-academic but missing affiliation")
        
        return errors
