# PubMed Pharma Research Tool

## Overview

This is a Python command-line application that fetches research papers from PubMed and identifies papers with authors affiliated with pharmaceutical/biotech companies. The tool exports filtered results to CSV format and provides a clean command-line interface with debugging capabilities.

**Current Status**: Fully functional and tested. The tool successfully connects to PubMed API, fetches research papers, identifies those with pharmaceutical/biotech company authors, and exports results to CSV format or console output.

## Recent Changes

**July 29, 2025:**
- ✓ Fixed Python version compatibility issues (upgraded from ^3.8 to ^3.8.1)
- ✓ Resolved pandas/numpy dependency conflicts by removing pandas dependency
- ✓ Implemented CSV export using standard library only (removed pandas dependency)
- ✓ Fixed type annotation issues in API module for better mypy compliance
- ✓ Successfully tested tool with COVID-19 vaccine query, finding 1 paper with pharma authors out of 5 total
- ✓ Verified all CLI features work: help, debug mode, file export, console output
- ✓ Tool demonstrates proper PubMed API integration with rate limiting and error handling

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

The application follows a modular, object-oriented architecture with clear separation of concerns:

### Package Structure
- **CLI Module** (`cli.py`): Command-line interface handling user input and orchestrating operations
- **API Client** (`api.py`): PubMed E-utilities API integration with rate limiting and error handling
- **Data Models** (`models.py`): Type-safe data structures using dataclasses
- **Processor** (`processor.py`): Business logic for filtering and organizing research papers
- **Utilities** (`utils.py`): Helper functions for author/affiliation classification

### Design Principles
- **Typed Python**: Full type annotations throughout the codebase for better maintainability
- **Modular Design**: Each module has a single responsibility with clear interfaces
- **Error Handling**: Comprehensive exception handling for API failures and data processing errors
- **Separation of Concerns**: API interaction, data processing, and CLI are completely separate

## Key Components

### PubMed API Client
- Handles HTTP requests to NCBI E-utilities API
- Implements proper rate limiting (3 requests/second as recommended by NCBI)
- Parses XML responses and converts to Python objects
- Supports full PubMed query syntax
- Includes retry logic and error handling

### Data Models
- **Paper**: Represents a research paper with metadata and authors
- **Author**: Contains author information including affiliation classification
- **SearchResult**: Aggregates search results with metadata

### Paper Processor
- Filters papers based on author affiliations
- Identifies non-academic authors using keyword matching
- Exports results to CSV format with proper formatting
- Handles data transformation and validation

### Affiliation Classification System
- Uses keyword matching to identify pharmaceutical/biotech companies
- Maintains lists of known company names and industry keywords
- Distinguishes between academic and non-academic institutions
- Extracts email addresses from author information

## Data Flow

1. **Input Processing**: CLI parses command-line arguments and validates query
2. **API Search**: PubMed API performs search using provided query
3. **Data Fetching**: Detailed paper information retrieved using paper IDs
4. **XML Parsing**: Raw XML responses converted to structured Python objects
5. **Affiliation Analysis**: Authors classified as academic or non-academic
6. **Filtering**: Papers with pharma/biotech authors selected
7. **Export**: Results formatted and exported to CSV or console

## External Dependencies

### Core Dependencies
- **requests**: HTTP client for API calls
- **lxml**: XML parsing for PubMed API responses
- **typing**: Type hints and annotations (Python standard library)

### Development Tools
- **Poetry**: Dependency management and packaging
- **Git**: Version control

### APIs
- **PubMed E-utilities**: NCBI's programmatic interface for literature search
  - Rate limited to 3 requests/second without API key
  - Supports complex query syntax with MeSH terms and field searches
  - Returns XML data that requires parsing

## Deployment Strategy

### Package Management
- Uses Poetry for dependency management and virtual environment isolation
- Provides executable command `get-papers-list` via Poetry scripts
- Includes proper package structure with `__init__.py` and version management

### Installation Process
1. Clone repository
2. Run `poetry install` to set up dependencies
3. Use `poetry run get-papers-list` or activate shell for direct command access

### Configuration
- No external configuration files required
- Optional email/API key can be provided for better rate limits
- Debug mode available via command-line flag
- Output destination configurable (file or console)

### Error Handling Strategy
- Network failures handled with retries and informative error messages
- XML parsing errors caught and reported clearly
- Invalid queries validated before API calls
- Missing data handled gracefully with optional fields