"""
SEC EDGAR connector for fetching financial filings and data.

This connector interfaces with the SEC EDGAR database to retrieve
10-K, 10-Q, and 8-K filings for public companies.
"""

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..base import (
    SourceConnector, DataSourceType, ConnectorResponse, ValidationResult,
    RateLimitConfig, RetryConfig, CircuitBreakerConfig
)
from ..validators import SECDataValidator, DataSanitizer


class SECConnector(SourceConnector):
    """
    Connector for SEC EDGAR database.
    
    Fetches financial filings including 10-K, 10-Q, and 8-K forms
    with proper rate limiting to comply with SEC guidelines.
    """
    
    # SEC EDGAR API endpoints
    BASE_URL = "https://data.sec.gov"
    COMPANY_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
    
    # SEC requires 10 requests per second maximum
    DEFAULT_RATE_CONFIG = RateLimitConfig(
        requests_per_second=10.0,
        requests_per_minute=600,
        requests_per_hour=36000,
        burst_size=10
    )
    
    def __init__(
        self,
        user_agent: str = "InsightEdge Credit Intelligence Platform contact@insightedge.com",
        rate_limit_config: Optional[RateLimitConfig] = None
    ):
        """
        Initialize SEC EDGAR connector.
        
        Args:
            user_agent: User agent string (required by SEC)
            rate_limit_config: Rate limiting configuration
        """
        # SEC requires a proper User-Agent header
        headers = {
            "User-Agent": user_agent,
            "Accept": "application/json, text/html, application/xml",
            "Accept-Encoding": "gzip, deflate",
            "Host": "data.sec.gov"
        }
        
        super().__init__(
            source_type=DataSourceType.SEC_EDGAR,
            base_url=self.BASE_URL,
            rate_limit_config=rate_limit_config or self.DEFAULT_RATE_CONFIG,
            retry_config=RetryConfig(max_attempts=3, base_delay=2.0),
            circuit_breaker_config=CircuitBreakerConfig(failure_threshold=5),
            headers=headers,
            timeout=30
        )
        
        # Cache for CIK lookups
        self._cik_cache: Dict[str, str] = {}
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        """
        Fetch SEC filing data for an entity.
        
        Args:
            entity_id: Company ticker symbol or CIK
            **kwargs: Additional parameters:
                - form_types: List of form types to fetch (default: ['10-K', '10-Q', '8-K'])
                - limit: Number of filings to retrieve (default: 10)
                - before_date: Only filings before this date
                - after_date: Only filings after this date
        
        Returns:
            ConnectorResponse with filing data
        """
        try:
            # Get CIK for the entity
            cik = await self._get_cik(entity_id)
            if not cik:
                return ConnectorResponse(
                    success=False,
                    error_message=f"Could not find CIK for entity: {entity_id}",
                    source_type=self.source_type,
                    timestamp=datetime.utcnow()
                )
            
            # Extract parameters
            form_types = kwargs.get('form_types', ['10-K', '10-Q', '8-K'])
            limit = kwargs.get('limit', 10)
            before_date = kwargs.get('before_date')
            after_date = kwargs.get('after_date')
            
            # Fetch company facts and recent filings
            company_facts = await self._fetch_company_facts(cik)
            recent_filings = await self._fetch_recent_filings(
                cik, form_types, limit, before_date, after_date
            )
            
            # Combine data
            raw_data = {
                'entity_id': entity_id,
                'cik': cik,
                'company_facts': company_facts,
                'recent_filings': recent_filings,
                'fetch_timestamp': datetime.utcnow().isoformat()
            }
            
            # Validate response
            validation_result = self.validate_response(raw_data)
            if not validation_result.is_valid:
                return ConnectorResponse(
                    success=False,
                    error_message=f"Validation failed: {validation_result.errors}",
                    source_type=self.source_type,
                    timestamp=datetime.utcnow()
                )
            
            # Transform data
            transformed_data = self.transform(raw_data)
            
            return ConnectorResponse(
                success=True,
                data=transformed_data,
                source_type=self.source_type,
                timestamp=datetime.utcnow(),
                metadata={
                    'cik': cik,
                    'filings_count': len(recent_filings),
                    'validation_warnings': validation_result.warnings
                }
            )
            
        except Exception as e:
            return ConnectorResponse(
                success=False,
                error_message=f"SEC EDGAR fetch failed: {str(e)}",
                source_type=self.source_type,
                timestamp=datetime.utcnow()
            )
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        """Validate SEC EDGAR response data."""
        errors = []
        warnings = []
        
        # Validate required fields
        required_fields = ['entity_id', 'cik', 'company_facts', 'recent_filings']
        for field in required_fields:
            if field not in response_data:
                errors.append(f"Missing required field: {field}")
        
        # Validate CIK format
        if 'cik' in response_data:
            cik_validation = SECDataValidator.validate_sec_filing({
                'cik': response_data['cik'],
                'form_type': '10-K',  # Dummy for validation
                'filing_date': '2023-01-01',  # Dummy for validation
                'accession_number': '0000000000-00-000000'  # Dummy for validation
            })
            if not cik_validation.is_valid:
                errors.extend(cik_validation.errors)
        
        # Validate filings structure
        if 'recent_filings' in response_data:
            filings = response_data['recent_filings']
            if not isinstance(filings, list):
                errors.append("recent_filings must be a list")
            else:
                for i, filing in enumerate(filings):
                    if not isinstance(filing, dict):
                        errors.append(f"Filing {i} must be a dictionary")
                        continue
                    
                    # Validate individual filing
                    filing_validation = SECDataValidator.validate_sec_filing(filing)
                    if not filing_validation.is_valid:
                        warnings.extend([f"Filing {i}: {error}" for error in filing_validation.errors])
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=response_data
        )
    
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform SEC EDGAR data into standardized format."""
        company_facts = raw_data.get('company_facts', {})
        recent_filings = raw_data.get('recent_filings', [])
        
        # Extract key financial metrics from company facts
        financial_metrics = self._extract_financial_metrics(company_facts)
        
        # Process recent filings
        processed_filings = []
        for filing in recent_filings:
            processed_filing = {
                'form_type': filing.get('form'),
                'filing_date': filing.get('filingDate'),
                'accession_number': filing.get('accessionNumber'),
                'report_date': filing.get('reportDate'),
                'file_number': filing.get('fileNumber'),
                'film_number': filing.get('filmNumber'),
                'description': DataSanitizer.sanitize_text(filing.get('description', ''), max_length=500),
                'size': filing.get('size'),
                'is_xbrl': filing.get('isXBRL', False),
                'is_inline_xbrl': filing.get('isInlineXBRL', False)
            }
            processed_filings.append(processed_filing)
        
        return {
            'entity_id': raw_data['entity_id'],
            'cik': raw_data['cik'],
            'company_name': company_facts.get('entityName', ''),
            'sic': company_facts.get('sic'),
            'sic_description': company_facts.get('sicDescription', ''),
            'insider_transaction_for_owner_exists': company_facts.get('tickers', []),
            'financial_metrics': financial_metrics,
            'recent_filings': processed_filings,
            'data_source': self.source_type.value,
            'last_updated': raw_data['fetch_timestamp']
        }
    
    async def _get_cik(self, entity_id: str) -> Optional[str]:
        """Get CIK (Central Index Key) for an entity."""
        # Check cache first
        if entity_id in self._cik_cache:
            return self._cik_cache[entity_id]
        
        # If entity_id is already a CIK (10 digits), use it directly
        if entity_id.isdigit() and len(entity_id) == 10:
            self._cik_cache[entity_id] = entity_id
            return entity_id
        
        try:
            # Fetch company tickers mapping
            response_data = await self._make_request("GET", "/files/company_tickers.json")
            
            # Search for ticker in the mapping
            for company_data in response_data.values():
                if isinstance(company_data, dict):
                    ticker = company_data.get('ticker', '').upper()
                    if ticker == entity_id.upper():
                        cik = str(company_data.get('cik_str', '')).zfill(10)
                        self._cik_cache[entity_id] = cik
                        return cik
            
            return None
            
        except Exception:
            return None
    
    async def _fetch_company_facts(self, cik: str) -> Dict[str, Any]:
        """Fetch company facts from SEC EDGAR."""
        try:
            endpoint = f"/api/xbrl/companyfacts/CIK{cik}.json"
            return await self._make_request("GET", endpoint)
        except Exception:
            return {}
    
    async def _fetch_recent_filings(
        self,
        cik: str,
        form_types: List[str],
        limit: int,
        before_date: Optional[datetime] = None,
        after_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """Fetch recent filings for a company."""
        try:
            endpoint = f"/submissions/CIK{cik}.json"
            response_data = await self._make_request("GET", endpoint)
            
            filings = response_data.get('filings', {}).get('recent', {})
            if not filings:
                return []
            
            # Extract filing data
            forms = filings.get('form', [])
            filing_dates = filings.get('filingDate', [])
            accession_numbers = filings.get('accessionNumber', [])
            report_dates = filings.get('reportDate', [])
            
            # Combine into list of dictionaries
            all_filings = []
            for i in range(len(forms)):
                if i >= len(filing_dates) or i >= len(accession_numbers):
                    break
                
                form_type = forms[i]
                filing_date_str = filing_dates[i]
                
                # Filter by form type
                if form_types and form_type not in form_types:
                    continue
                
                # Parse filing date
                try:
                    filing_date = datetime.strptime(filing_date_str, '%Y-%m-%d')
                except ValueError:
                    continue
                
                # Filter by date range
                if before_date and filing_date >= before_date:
                    continue
                if after_date and filing_date <= after_date:
                    continue
                
                filing_info = {
                    'form': form_type,
                    'filingDate': filing_date_str,
                    'accessionNumber': accession_numbers[i],
                    'reportDate': report_dates[i] if i < len(report_dates) else None,
                    'fileNumber': filings.get('fileNumber', [None] * len(forms))[i],
                    'filmNumber': filings.get('filmNumber', [None] * len(forms))[i],
                    'description': filings.get('description', [None] * len(forms))[i],
                    'size': filings.get('size', [None] * len(forms))[i],
                    'isXBRL': filings.get('isXBRL', [False] * len(forms))[i],
                    'isInlineXBRL': filings.get('isInlineXBRL', [False] * len(forms))[i]
                }
                all_filings.append(filing_info)
            
            # Sort by filing date (most recent first) and limit
            all_filings.sort(key=lambda x: x['filingDate'], reverse=True)
            return all_filings[:limit]
            
        except Exception:
            return []
    
    def _extract_financial_metrics(self, company_facts: Dict[str, Any]) -> Dict[str, Any]:
        """Extract key financial metrics from company facts."""
        facts = company_facts.get('facts', {})
        
        # Common GAAP concepts to extract
        gaap_concepts = {
            'Assets': 'total_assets',
            'Liabilities': 'total_liabilities',
            'StockholdersEquity': 'shareholders_equity',
            'Revenues': 'revenue',
            'NetIncomeLoss': 'net_income',
            'CashAndCashEquivalentsAtCarryingValue': 'cash_and_equivalents',
            'LongTermDebt': 'long_term_debt',
            'CurrentAssets': 'current_assets',
            'CurrentLiabilities': 'current_liabilities'
        }
        
        extracted_metrics = {}
        
        # Extract from US-GAAP facts
        us_gaap = facts.get('us-gaap', {})
        for gaap_concept, metric_name in gaap_concepts.items():
            concept_data = us_gaap.get(gaap_concept, {})
            if concept_data:
                # Get the most recent annual value
                units = concept_data.get('units', {})
                usd_data = units.get('USD', [])
                
                if usd_data:
                    # Find most recent 10-K filing data
                    annual_data = [
                        item for item in usd_data
                        if item.get('form') == '10-K' and item.get('val') is not None
                    ]
                    
                    if annual_data:
                        # Sort by end date and get most recent
                        annual_data.sort(key=lambda x: x.get('end', ''), reverse=True)
                        extracted_metrics[metric_name] = annual_data[0]['val']
        
        return extracted_metrics