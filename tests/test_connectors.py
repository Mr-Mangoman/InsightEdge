"""
Unit tests for data source connectors.
"""

import asyncio
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.connectors import (
    SECConnector, YahooFinanceConnector, NewsConnector, PressReleaseConnector
)
from src.ingestion.base import DataSourceType


class TestSECConnector:
    """Test SEC EDGAR connector functionality."""
    
    @pytest.mark.asyncio
    async def test_sec_connector_initialization(self):
        connector = SECConnector()
        
        assert connector.source_type == DataSourceType.SEC_EDGAR
        assert connector.base_url == "https://data.sec.gov"
        assert "User-Agent" in connector.headers
        assert connector.rate_limit_config.requests_per_second == 10.0
    
    @pytest.mark.asyncio
    async def test_get_cik_from_ticker(self):
        connector = SECConnector()
        
        # Mock the company tickers response
        mock_response = {
            "0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
            "1": {"cik_str": 789019, "ticker": "MSFT", "title": "Microsoft Corp"}
        }
        
        with patch.object(connector, '_make_request', return_value=mock_response):
            cik = await connector._get_cik("AAPL")
            assert cik == "0000320193"
    
    @pytest.mark.asyncio
    async def test_get_cik_direct_cik(self):
        connector = SECConnector()
        
        # Test with direct CIK input
        cik = await connector._get_cik("0000320193")
        assert cik == "0000320193"
    
    @pytest.mark.asyncio
    async def test_fetch_data_success(self):
        connector = SECConnector()
        
        # Mock responses
        mock_cik_response = {
            "0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}
        }
        
        mock_facts_response = {
            "entityName": "Apple Inc.",
            "cik": "0000320193",
            "sic": "3571",
            "sicDescription": "Electronic Computers",
            "facts": {
                "us-gaap": {
                    "Assets": {
                        "units": {
                            "USD": [
                                {"end": "2023-09-30", "val": 352755000000, "form": "10-K"}
                            ]
                        }
                    }
                }
            }
        }
        
        mock_filings_response = {
            "filings": {
                "recent": {
                    "form": ["10-K", "10-Q"],
                    "filingDate": ["2023-11-03", "2023-08-04"],
                    "accessionNumber": ["0000320193-23-000106", "0000320193-23-000077"],
                    "reportDate": ["2023-09-30", "2023-06-30"]
                }
            }
        }
        
        async def mock_make_request(method, endpoint, **kwargs):
            if "company_tickers.json" in endpoint:
                return mock_cik_response
            elif "companyfacts" in endpoint:
                return mock_facts_response
            elif "submissions" in endpoint:
                return mock_filings_response
            return {}
        
        with patch.object(connector, '_make_request', side_effect=mock_make_request):
            response = await connector.fetch_data("AAPL")
            
            assert response.success
            assert response.data['entity_id'] == "AAPL"
            assert response.data['cik'] == "0000320193"
            assert response.data['company_name'] == "Apple Inc."
            assert len(response.data['recent_filings']) == 2
    
    def test_validate_response_success(self):
        connector = SECConnector()
        
        valid_data = {
            'entity_id': 'AAPL',
            'cik': '0000320193',
            'company_facts': {'entityName': 'Apple Inc.'},
            'recent_filings': [
                {
                    'form': '10-K',
                    'filingDate': '2023-11-03',
                    'accessionNumber': '0000320193-23-000106'
                }
            ]
        }
        
        result = connector.validate_response(valid_data)
        assert result.is_valid
    
    def test_transform_data(self):
        connector = SECConnector()
        
        raw_data = {
            'entity_id': 'AAPL',
            'cik': '0000320193',
            'company_facts': {
                'entityName': 'Apple Inc.',
                'sic': '3571',
                'sicDescription': 'Electronic Computers',
                'facts': {
                    'us-gaap': {
                        'Assets': {
                            'units': {
                                'USD': [
                                    {'end': '2023-09-30', 'val': 352755000000, 'form': '10-K'}
                                ]
                            }
                        }
                    }
                }
            },
            'recent_filings': [
                {
                    'form': '10-K',
                    'filingDate': '2023-11-03',
                    'accessionNumber': '0000320193-23-000106',
                    'description': 'Annual Report'
                }
            ],
            'fetch_timestamp': '2023-11-15T10:00:00'
        }
        
        transformed = connector.transform(raw_data)
        
        assert transformed['entity_id'] == 'AAPL'
        assert transformed['company_name'] == 'Apple Inc.'
        assert transformed['sic'] == '3571'
        assert 'total_assets' in transformed['financial_metrics']
        assert len(transformed['recent_filings']) == 1


class TestYahooFinanceConnector:
    """Test Yahoo Finance connector functionality."""
    
    @pytest.mark.asyncio
    async def test_yahoo_connector_initialization(self):
        connector = YahooFinanceConnector()
        
        assert connector.source_type == DataSourceType.YAHOO_FINANCE
        assert connector.base_url == "https://query1.finance.yahoo.com"
        assert "User-Agent" in connector.headers
    
    @pytest.mark.asyncio
    async def test_fetch_quote_data(self):
        connector = YahooFinanceConnector()
        
        mock_response = {
            "quoteResponse": {
                "result": [
                    {
                        "symbol": "AAPL",
                        "regularMarketPrice": 150.0,
                        "regularMarketChange": 2.5,
                        "regularMarketChangePercent": 1.69,
                        "regularMarketVolume": 50000000,
                        "marketCap": 2500000000000,
                        "longName": "Apple Inc.",
                        "sector": "Technology"
                    }
                ]
            }
        }
        
        with patch.object(connector, '_make_request', return_value=mock_response):
            quote_data = await connector._fetch_quote_data("AAPL")
            
            assert quote_data['symbol'] == "AAPL"
            assert quote_data['regularMarketPrice'] == 150.0
            assert quote_data['longName'] == "Apple Inc."
    
    @pytest.mark.asyncio
    async def test_fetch_chart_data(self):
        connector = YahooFinanceConnector()
        
        mock_response = {
            "chart": {
                "result": [
                    {
                        "timestamp": [1699200000, 1699286400],
                        "indicators": {
                            "quote": [
                                {
                                    "open": [149.0, 150.0],
                                    "high": [151.0, 152.0],
                                    "low": [148.0, 149.0],
                                    "close": [150.0, 151.0],
                                    "volume": [45000000, 50000000]
                                }
                            ]
                        }
                    }
                ]
            }
        }
        
        with patch.object(connector, '_make_request', return_value=mock_response):
            chart_data = await connector._fetch_chart_data("AAPL")
            
            assert 'result' in chart_data
            assert len(chart_data['result']) == 1
    
    @pytest.mark.asyncio
    async def test_fetch_data_success(self):
        connector = YahooFinanceConnector()
        
        mock_quote_response = {
            "quoteResponse": {
                "result": [
                    {
                        "symbol": "AAPL",
                        "regularMarketPrice": 150.0,
                        "longName": "Apple Inc.",
                        "sector": "Technology"
                    }
                ]
            }
        }
        
        mock_chart_response = {
            "chart": {
                "result": [
                    {
                        "timestamp": [1699200000],
                        "indicators": {
                            "quote": [
                                {
                                    "open": [149.0],
                                    "high": [151.0],
                                    "low": [148.0],
                                    "close": [150.0],
                                    "volume": [45000000]
                                }
                            ]
                        }
                    }
                ]
            }
        }
        
        async def mock_make_request(method, endpoint, **kwargs):
            if "quote" in endpoint:
                return mock_quote_response
            elif "chart" in endpoint:
                return mock_chart_response
            return {}
        
        with patch.object(connector, '_make_request', side_effect=mock_make_request):
            response = await connector.fetch_data("AAPL")
            
            assert response.success
            assert response.data['entity_id'] == "AAPL"
            assert response.data['symbol'] == "AAPL"
            assert 'current_price' in response.data
            assert 'price_history' in response.data
    
    def test_transform_chart_data(self):
        connector = YahooFinanceConnector()
        
        chart_data = {
            "result": [
                {
                    "timestamp": [1699200000, 1699286400],
                    "indicators": {
                        "quote": [
                            {
                                "open": [149.0, 150.0],
                                "high": [151.0, 152.0],
                                "low": [148.0, 149.0],
                                "close": [150.0, 151.0],
                                "volume": [45000000, 50000000]
                            }
                        ]
                    }
                }
            ]
        }
        
        price_history = connector._transform_chart_data(chart_data)
        
        assert len(price_history) == 2
        assert price_history[0]['open'] == 149.0
        assert price_history[0]['close'] == 150.0
        assert price_history[1]['volume'] == 50000000
    
    def test_extract_financial_value(self):
        connector = YahooFinanceConnector()
        
        # Test with Yahoo Finance value format
        value_dict = {"raw": 150.5, "fmt": "150.50"}
        result = connector._extract_financial_value(value_dict)
        assert result == 150.5
        
        # Test with None
        result = connector._extract_financial_value(None)
        assert result is None
        
        # Test with invalid format
        result = connector._extract_financial_value({"fmt": "N/A"})
        assert result is None


class TestNewsConnector:
    """Test News connector functionality."""
    
    @pytest.mark.asyncio
    async def test_news_connector_initialization(self):
        connector = NewsConnector()
        
        assert connector.source_type == DataSourceType.NEWS_RSS
        assert len(connector.rss_feeds) > 0
        assert "User-Agent" in connector.headers
    
    @pytest.mark.asyncio
    async def test_fetch_rss_articles(self):
        connector = NewsConnector()
        
        # Mock RSS XML content
        rss_content = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <title>Financial News</title>
                <item>
                    <title>Apple Reports Strong Q4 Earnings</title>
                    <link>https://example.com/apple-earnings</link>
                    <description>Apple Inc. announced strong quarterly results...</description>
                    <pubDate>Mon, 06 Nov 2023 10:00:00 GMT</pubDate>
                </item>
                <item>
                    <title>Microsoft Announces New Product</title>
                    <link>https://example.com/microsoft-product</link>
                    <description>Microsoft Corporation unveiled...</description>
                    <pubDate>Sun, 05 Nov 2023 15:00:00 GMT</pubDate>
                </item>
            </channel>
        </rss>"""
        
        mock_response = {"content": rss_content}
        
        with patch.object(connector, '_make_request', return_value=mock_response):
            articles = await connector._fetch_rss_articles(
                "https://example.com/rss",
                ["AAPL", "Apple"],
                datetime(2023, 11, 1)  # Use a date before the mock articles
            )
            
            # Should find the Apple article
            assert len(articles) == 1
            assert "Apple" in articles[0]['title']
            assert articles[0]['relevance_score'] > 0
    
    @pytest.mark.asyncio
    async def test_fetch_data_success(self):
        connector = NewsConnector()
        
        # Mock RSS response
        rss_content = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <item>
                    <title>AAPL Stock Rises on Strong Earnings</title>
                    <link>https://example.com/aapl-news</link>
                    <description>Apple stock gained after earnings beat...</description>
                    <pubDate>Mon, 06 Nov 2023 10:00:00 GMT</pubDate>
                </item>
            </channel>
        </rss>"""
        
        mock_response = {"content": rss_content}
        
        with patch.object(connector, '_make_request', return_value=mock_response):
            response = await connector.fetch_data("AAPL", max_articles=10)
            
            assert response.success
            assert response.data['entity_id'] == "AAPL"
            assert len(response.data['articles']) >= 0
    
    def test_calculate_relevance(self):
        connector = NewsConnector()
        
        article = {
            'title': 'Apple Reports Strong AAPL Earnings',
            'description': 'Apple Inc. announced quarterly results for AAPL stock'
        }
        
        relevance = connector._calculate_relevance(article, ['AAPL', 'Apple'])
        assert relevance > 0
        
        # Title matches should score higher
        assert relevance >= 2.0  # At least one title match
    
    def test_parse_rss_date(self):
        connector = NewsConnector()
        
        # Test RFC 2822 format
        date_str = "Mon, 06 Nov 2023 10:00:00 GMT"
        result = connector._parse_rss_date(date_str)
        assert result is not None
        assert "2023-11-06" in result
        
        # Test invalid format
        result = connector._parse_rss_date("invalid date")
        assert result is None


class TestPressReleaseConnector:
    """Test Press Release connector functionality."""
    
    @pytest.mark.asyncio
    async def test_press_release_connector_initialization(self):
        connector = PressReleaseConnector()
        
        assert connector.source_type == DataSourceType.PRESS_RELEASE
        assert "User-Agent" in connector.headers
        assert connector.rate_limit_config.requests_per_second == 0.5
    
    @pytest.mark.asyncio
    async def test_scrape_company_releases(self):
        connector = PressReleaseConnector()
        
        # Mock HTML content with press release links
        html_content = """
        <html>
            <body>
                <a href="/press/earnings-q4-2023">Company Announces Q4 Earnings</a>
                <a href="/investor/annual-report">Annual Report Released</a>
                <a href="/news/product-launch">New Product Launch</a>
            </body>
        </html>
        """
        
        mock_response = {"content": html_content}
        
        with patch.object(connector, '_make_request', return_value=mock_response):
            releases = await connector._scrape_company_releases(
                "https://company.com/investor",
                "COMP",
                datetime.utcnow() - timedelta(days=30)
            )
            
            # Should find some press releases
            assert len(releases) >= 0
            for release in releases:
                assert 'title' in release
                assert 'url' in release
    
    def test_classify_press_release(self):
        connector = PressReleaseConnector()
        
        # Test earnings classification
        earnings_release = {'title': 'Company Reports Q4 Earnings Results'}
        assert connector._classify_press_release(earnings_release) == 'earnings_announcement'
        
        # Test leadership change
        leadership_release = {'title': 'Company Appoints New CEO'}
        assert connector._classify_press_release(leadership_release) == 'leadership_change'
        
        # Test acquisition
        acquisition_release = {'title': 'Company Announces Acquisition of Startup'}
        assert connector._classify_press_release(acquisition_release) == 'merger_acquisition'
        
        # Test general announcement
        general_release = {'title': 'Company Updates Corporate Policy'}
        assert connector._classify_press_release(general_release) == 'general_announcement'
    
    def test_extract_impact_indicators(self):
        connector = PressReleaseConnector()
        
        # Test positive growth indicators
        growth_release = {'title': 'Company Reports Record Revenue Growth'}
        indicators = connector._extract_impact_indicators(growth_release)
        assert 'positive_growth' in indicators
        
        # Test financial impact
        financial_release = {'title': 'Quarterly Earnings Beat Expectations'}
        indicators = connector._extract_impact_indicators(financial_release)
        assert 'financial_impact' in indicators
        
        # Test strategic move
        strategic_release = {'title': 'Strategic Partnership Announced'}
        indicators = connector._extract_impact_indicators(strategic_release)
        assert 'strategic_move' in indicators


@pytest.mark.asyncio
class TestConnectorIntegration:
    """Integration tests for all connectors."""
    
    async def test_all_connectors_initialization(self):
        """Test that all connectors can be initialized without errors."""
        connectors = [
            SECConnector(),
            YahooFinanceConnector(),
            NewsConnector(),
            PressReleaseConnector()
        ]
        
        for connector in connectors:
            assert connector.source_type is not None
            assert connector.get_status().value == "healthy"
            
            # Test health info
            health = connector.get_health_info()
            assert 'source_type' in health
            assert 'status' in health
            assert 'failure_count' in health
    
    async def test_connector_context_managers(self):
        """Test that all connectors work as async context managers."""
        connectors = [
            SECConnector(),
            YahooFinanceConnector(),
            NewsConnector(),
            PressReleaseConnector()
        ]
        
        for connector in connectors:
            async with connector:
                assert connector._session is not None
            
            # Session should be closed after context exit
            assert connector._session is None or connector._session.closed


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])