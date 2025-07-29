"""
Command-line interface for the PubMed Pharma Research Tool.
"""

import argparse
import logging
import sys
from typing import Optional

from .api import PubMedAPI, PubMedAPIError
from .processor import PaperProcessor
from .models import SearchResult


def setup_logging(debug: bool = False) -> None:
    """
    Set up logging configuration.
    
    Args:
        debug: Enable debug logging if True
    """
    level = logging.DEBUG if debug else logging.INFO
    format_str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s' if debug else '%(levelname)s: %(message)s'
    
    logging.basicConfig(
        level=level,
        format=format_str,
        handlers=[logging.StreamHandler(sys.stderr)]
    )


def create_parser() -> argparse.ArgumentParser:
    """
    Create and configure argument parser.
    
    Returns:
        Configured ArgumentParser instance
    """
    parser = argparse.ArgumentParser(
        prog='get-papers-list',
        description='Fetch research papers from PubMed and identify those with pharmaceutical/biotech company authors',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "cancer AND drug therapy"
  %(prog)s "COVID-19 AND vaccine" --file results.csv
  %(prog)s "diabetes[MeSH] AND insulin" --debug
  %(prog)s "author name[Author] AND pharmaceutical" -f output.csv -d

Query Syntax:
  The tool supports PubMed's full query syntax including:
  - Boolean operators: AND, OR, NOT
  - Field tags: [Author], [Title], [MeSH], [PDAT]
  - Wildcards and phrase searching
  - Date ranges: 2020:2023[PDAT]

For more information on PubMed search syntax, visit:
https://pubmed.ncbi.nlm.nih.gov/help/
        """
    )
    
    parser.add_argument(
        'query',
        help='PubMed search query (supports full PubMed syntax)'
    )
    
    parser.add_argument(
        '-f', '--file',
        type=str,
        help='Filename to save results as CSV (default: print to console)'
    )
    
    parser.add_argument(
        '-d', '--debug',
        action='store_true',
        help='Enable debug output'
    )
    
    parser.add_argument(
        '--max-results',
        type=int,
        default=100,
        help='Maximum number of papers to fetch (default: 100)'
    )
    
    parser.add_argument(
        '--email',
        type=str,
        help='Email address for PubMed API identification (recommended)'
    )
    
    return parser


def run_search(
    query: str,
    max_results: int = 100,
    email: Optional[str] = None,
    debug: bool = False
) -> SearchResult:
    """
    Execute PubMed search and return results.
    
    Args:
        query: PubMed search query
        max_results: Maximum number of results to fetch
        email: Email address for API identification
        debug: Enable debug logging
        
    Returns:
        SearchResult object
        
    Raises:
        PubMedAPIError: If search fails
    """
    logger = logging.getLogger(__name__)
    
    # Initialize API client
    api = PubMedAPI(email=email)
    processor = PaperProcessor()
    
    logger.info(f"Starting search for query: {query}")
    
    # Search for papers
    pubmed_ids = api.search_papers(query, max_results=max_results)
    
    if not pubmed_ids:
        logger.warning("No papers found for the given query")
        return SearchResult(query=query, total_count=0, papers=[])
    
    # Fetch paper details
    logger.info(f"Fetching details for {len(pubmed_ids)} papers...")
    papers = api.fetch_paper_details(pubmed_ids)
    
    # Process and filter results
    result = processor.create_search_result(query, papers)
    
    # Validate results
    if debug:
        errors = processor.validate_papers(result.papers)
        if errors:
            logger.warning(f"Validation errors found: {len(errors)}")
            for error in errors[:5]:  # Show first 5 errors
                logger.warning(f"  {error}")
    
    return result


def main() -> None:
    """Main entry point for the CLI application."""
    parser = create_parser()
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(debug=args.debug)
    logger = logging.getLogger(__name__)
    
    try:
        # Execute search
        result = run_search(
            query=args.query,
            max_results=args.max_results,
            email=args.email,
            debug=args.debug
        )
        
        # Process results
        processor = PaperProcessor()
        
        if args.file:
            # Export to file
            csv_content = processor.export_to_csv(result.papers, filename=args.file)
            print(f"Exported {result.filtered_count} papers to {args.file}")
        else:
            # Print to console
            if result.papers:
                csv_content = processor.export_to_csv(result.papers)
                print(csv_content)
            else:
                print("No papers with pharmaceutical/biotech company authors found.")
        
        # Print summary
        if args.debug or not result.papers:
            processor.print_summary(result)
        
    except PubMedAPIError as e:
        logger.error(f"PubMed API error: {e}")
        sys.exit(1)
    
    except KeyboardInterrupt:
        logger.info("Search interrupted by user")
        sys.exit(1)
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        if args.debug:
            raise
        sys.exit(1)


if __name__ == '__main__':
    main()
