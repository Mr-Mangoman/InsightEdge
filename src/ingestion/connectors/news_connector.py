"""
News and press release connectors for fetching unstructured text data.

This module provides connectors for RSS feeds, news APIs, and web scraping
of press releases and financial news.
"""

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from ..base import (
    SourceConnector, DataSourceType, ConnectorResponse, ValidationResult,
    RateLimitConfig, RetryConfig, CircuitBreakerConfig
)
from ..validators import EventDataValidator, DataSanitizer


class NewsConnector(SourceConnector):
    """
    Connector for RSS news feeds and news APIs.
    
    Fetches financial news articles from various RSS feeds
    and news API endpoints.
    """
    
    # Common financial news RSS feeds
    DEFAULT_RSS_FEEDS = [
        "https://feeds.finance.yahoo.com/rss/2.0/headline",
        "https://www.reuters.com/business/finance/rss",
        "https://www.marketwatch.com/rss/topstories",
        "https://feeds.bloomberg.com/markets/news.rss"
    ]
    
    DEFAULT_RATE_CONFIG = RateLimitConfig(
        requests_per_second=1.0,
        requests_per_minute=50,
        requests_per_hour=2000,
        burst_size=3
    )
    
    def __init__(
        self,
        rss_feeds: Optional[List[str]] = None,
        rate_limit_config: Optional[RateLimitConfig] = None
    ):
        """
        Initialize News connector.
        
        Args:
            rss_feeds: List of RSS feed URLs to monitor
            rate_limit_config: Rate limiting configuration
        """
        self.rss_feeds = rss_feeds or self.DEFAULT_RSS_FEEDS
        
        headers = {
            "User-Agent": "InsightEdge News Aggregator 1.0 (contact@insightedge.com)",
            "Accept": "application/rss+xml, application/xml, text/xml, text/html, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate"
        }
        
        super().__init__(
            source_type=DataSourceType.NEWS_RSS,
            base_url="",  # Will use full URLs for RSS feeds
            rate_limit_config=rate_limit_config or self.DEFAULT_RATE_CONFIG,
            retry_config=RetryConfig(max_attempts=3, base_delay=2.0),
            circuit_breaker_config=CircuitBreakerConfig(failure_threshold=3),
            headers=headers,
            timeout=20
        )
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        """
        Fetch news articles related to an entity.
        
        Args:
            entity_id: Company ticker symbol or name to search for
            **kwargs: Additional parameters:
                - max_articles: Maximum number of articles to return (default: 50)
                - hours_back: How many hours back to search (default: 24)
                - keywords: Additional keywords to search for
                - sources: Specific RSS feeds to use (overrides default)
        
        Returns:
            ConnectorResponse with news articles
        """
        try:
            max_articles = kwargs.get('max_articles', 50)
            hours_back = kwargs.get('hours_back', 24)
            keywords = kwargs.get('keywords', [])
            sources = kwargs.get('sources', self.rss_feeds)
            
            # Build search terms
            search_terms = [entity_id.upper()]
            if keywords:
                search_terms.extend(keywords)
            
            # Fetch articles from all sources
            all_articles = []
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
            
            for feed_url in sources:
                try:
                    articles = await self._fetch_rss_articles(feed_url, search_terms, cutoff_time)
                    all_articles.extend(articles)
                except Exception as e:
                    # Log error but continue with other feeds
                    continue
            
            # Sort by publication date and limit
            all_articles.sort(key=lambda x: x.get('published_date', ''), reverse=True)
            filtered_articles = all_articles[:max_articles]
            
            raw_data = {
                'entity_id': entity_id,
                'search_terms': search_terms,
                'articles': filtered_articles,
                'total_sources': len(sources),
                'successful_sources': len([a for a in all_articles if a]),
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
                    'articles_count': len(filtered_articles),
                    'sources_used': len(sources),
                    'validation_warnings': validation_result.warnings
                }
            )
            
        except Exception as e:
            return ConnectorResponse(
                success=False,
                error_message=f"News fetch failed: {str(e)}",
                source_type=self.source_type,
                timestamp=datetime.utcnow()
            )
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        """Validate news response data."""
        errors = []
        warnings = []
        
        # Validate required fields
        required_fields = ['entity_id', 'articles', 'fetch_timestamp']
        for field in required_fields:
            if field not in response_data:
                errors.append(f"Missing required field: {field}")
        
        # Validate articles structure
        if 'articles' in response_data:
            articles = response_data['articles']
            if not isinstance(articles, list):
                errors.append("Articles must be a list")
            else:
                for i, article in enumerate(articles):
                    if not isinstance(article, dict):
                        warnings.append(f"Article {i} is not a dictionary")
                        continue
                    
                    # Check for required article fields
                    required_article_fields = ['title', 'url', 'published_date']
                    for field in required_article_fields:
                        if field not in article:
                            warnings.append(f"Article {i} missing field: {field}")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=response_data
        )
    
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform news data into standardized format."""
        articles = raw_data.get('articles', [])
        
        # Process articles
        processed_articles = []
        for article in articles:
            processed_article = {
                'title': DataSanitizer.sanitize_text(article.get('title', ''), max_length=500),
                'description': DataSanitizer.sanitize_text(article.get('description', ''), max_length=1000),
                'url': DataSanitizer.sanitize_url(article.get('url', '')),
                'published_date': article.get('published_date'),
                'source': article.get('source', ''),
                'author': DataSanitizer.sanitize_text(article.get('author', ''), max_length=255),
                'category': article.get('category', ''),
                'relevance_score': article.get('relevance_score', 0.0),
                'sentiment': article.get('sentiment', 'neutral'),
                'keywords': article.get('keywords', [])
            }
            processed_articles.append(processed_article)
        
        return {
            'entity_id': raw_data['entity_id'],
            'search_terms': raw_data['search_terms'],
            'articles': processed_articles,
            'summary': {
                'total_articles': len(processed_articles),
                'sources_count': raw_data.get('total_sources', 0),
                'date_range': self._get_date_range(processed_articles),
                'sentiment_distribution': self._get_sentiment_distribution(processed_articles)
            },
            'data_source': self.source_type.value,
            'last_updated': raw_data['fetch_timestamp']
        }
    
    async def _fetch_rss_articles(
        self,
        feed_url: str,
        search_terms: List[str],
        cutoff_time: datetime
    ) -> List[Dict[str, Any]]:
        """Fetch articles from an RSS feed."""
        try:
            # Make request to RSS feed
            response_data = await self._make_request("GET", feed_url)
            
            # Parse RSS content
            if isinstance(response_data, dict) and 'content' in response_data:
                rss_content = response_data['content']
            else:
                return []
            
            # Parse XML
            try:
                root = ET.fromstring(rss_content)
            except ET.ParseError:
                # Try with BeautifulSoup for malformed XML
                soup = BeautifulSoup(rss_content, 'xml')
                root = ET.fromstring(str(soup))
            
            articles = []
            
            # Parse RSS items
            for item in root.findall('.//item'):
                article = self._parse_rss_item(item, feed_url)
                
                if not article:
                    continue
                
                # Check if article is recent enough
                pub_date = article.get('published_date')
                if pub_date:
                    try:
                        # Handle different date formats
                        if 'GMT' in pub_date or 'UTC' in pub_date:
                            article_date = datetime.strptime(pub_date.replace('GMT', '').replace('UTC', '').strip(), '%a, %d %b %Y %H:%M:%S')
                        else:
                            article_date = datetime.fromisoformat(pub_date.replace('Z', '+00:00'))
                        
                        if article_date < cutoff_time:
                            continue
                    except (ValueError, TypeError):
                        # If we can't parse the date, include the article anyway
                        pass
                
                # Check relevance to search terms
                relevance_score = self._calculate_relevance(article, search_terms)
                if relevance_score > 0:
                    article['relevance_score'] = relevance_score
                    articles.append(article)
            
            return articles
            
        except Exception:
            return []
    
    def _parse_rss_item(self, item: ET.Element, source_url: str) -> Optional[Dict[str, Any]]:
        """Parse an RSS item into article data."""
        try:
            title_elem = item.find('title')
            link_elem = item.find('link')
            desc_elem = item.find('description')
            pub_date_elem = item.find('pubDate')
            author_elem = item.find('author') or item.find('dc:creator', {'dc': 'http://purl.org/dc/elements/1.1/'})
            category_elem = item.find('category')
            
            # Extract basic information
            title = title_elem.text if title_elem is not None else ''
            url = link_elem.text if link_elem is not None else ''
            description = desc_elem.text if desc_elem is not None else ''
            
            if not title or not url:
                return None
            
            # Parse publication date
            pub_date = None
            if pub_date_elem is not None:
                pub_date = self._parse_rss_date(pub_date_elem.text)
            
            # Extract source name from URL
            source_name = urlparse(source_url).netloc
            
            return {
                'title': title,
                'description': description,
                'url': url,
                'published_date': pub_date,
                'source': source_name,
                'author': author_elem.text if author_elem is not None else '',
                'category': category_elem.text if category_elem is not None else '',
                'sentiment': 'neutral'  # Will be analyzed later
            }
            
        except Exception:
            return None
    
    def _parse_rss_date(self, date_str: str) -> Optional[str]:
        """Parse RSS date string into ISO format."""
        try:
            # Common RSS date formats
            formats = [
                '%a, %d %b %Y %H:%M:%S %z',
                '%a, %d %b %Y %H:%M:%S GMT',
                '%Y-%m-%dT%H:%M:%S%z',
                '%Y-%m-%d %H:%M:%S'
            ]
            
            for fmt in formats:
                try:
                    dt = datetime.strptime(date_str.strip(), fmt)
                    return dt.isoformat()
                except ValueError:
                    continue
            
            return None
            
        except Exception:
            return None
    
    def _calculate_relevance(self, article: Dict[str, Any], search_terms: List[str]) -> float:
        """Calculate relevance score for an article."""
        title = article.get('title', '').lower()
        description = article.get('description', '').lower()
        
        score = 0.0
        
        for term in search_terms:
            term_lower = term.lower()
            
            # Title matches are more important
            title_matches = len(re.findall(re.escape(term_lower), title))
            score += title_matches * 2.0
            
            # Description matches
            desc_matches = len(re.findall(re.escape(term_lower), description))
            score += desc_matches * 1.0
        
        return min(score, 10.0)  # Cap at 10.0
    
    def _get_date_range(self, articles: List[Dict[str, Any]]) -> Dict[str, Optional[str]]:
        """Get date range of articles."""
        dates = [a.get('published_date') for a in articles if a.get('published_date')]
        
        if not dates:
            return {'earliest': None, 'latest': None}
        
        return {
            'earliest': min(dates),
            'latest': max(dates)
        }
    
    def _get_sentiment_distribution(self, articles: List[Dict[str, Any]]) -> Dict[str, int]:
        """Get sentiment distribution of articles."""
        sentiments = [a.get('sentiment', 'neutral') for a in articles]
        
        return {
            'positive': sentiments.count('positive'),
            'negative': sentiments.count('negative'),
            'neutral': sentiments.count('neutral')
        }


class PressReleaseConnector(SourceConnector):
    """
    Connector for company press releases via web scraping.
    
    Scrapes press releases from company investor relations pages
    and PR distribution services.
    """
    
    # Common PR distribution services
    PR_SERVICES = [
        "https://www.prnewswire.com",
        "https://www.businesswire.com",
        "https://www.globenewswire.com"
    ]
    
    DEFAULT_RATE_CONFIG = RateLimitConfig(
        requests_per_second=0.5,  # Conservative for web scraping
        requests_per_minute=20,
        requests_per_hour=500,
        burst_size=2
    )
    
    def __init__(
        self,
        rate_limit_config: Optional[RateLimitConfig] = None
    ):
        """
        Initialize Press Release connector.
        
        Args:
            rate_limit_config: Rate limiting configuration
        """
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
        
        super().__init__(
            source_type=DataSourceType.PRESS_RELEASE,
            base_url="",  # Will use full URLs
            rate_limit_config=rate_limit_config or self.DEFAULT_RATE_CONFIG,
            retry_config=RetryConfig(max_attempts=2, base_delay=3.0),
            circuit_breaker_config=CircuitBreakerConfig(failure_threshold=3),
            headers=headers,
            timeout=30
        )
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        """
        Fetch press releases for an entity.
        
        Args:
            entity_id: Company ticker symbol or name
            **kwargs: Additional parameters:
                - company_url: Company investor relations URL
                - max_releases: Maximum number of releases to return (default: 20)
                - days_back: How many days back to search (default: 30)
        
        Returns:
            ConnectorResponse with press releases
        """
        try:
            company_url = kwargs.get('company_url')
            max_releases = kwargs.get('max_releases', 20)
            days_back = kwargs.get('days_back', 30)
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            # Collect press releases from various sources
            all_releases = []
            
            # If company URL provided, scrape from there
            if company_url:
                company_releases = await self._scrape_company_releases(
                    company_url, entity_id, cutoff_date
                )
                all_releases.extend(company_releases)
            
            # Search PR distribution services
            for service_url in self.PR_SERVICES:
                try:
                    service_releases = await self._search_pr_service(
                        service_url, entity_id, cutoff_date
                    )
                    all_releases.extend(service_releases)
                except Exception:
                    continue
            
            # Sort by date and limit
            all_releases.sort(key=lambda x: x.get('published_date', ''), reverse=True)
            filtered_releases = all_releases[:max_releases]
            
            raw_data = {
                'entity_id': entity_id,
                'press_releases': filtered_releases,
                'sources_searched': len(self.PR_SERVICES) + (1 if company_url else 0),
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
                    'releases_count': len(filtered_releases),
                    'sources_searched': raw_data['sources_searched'],
                    'validation_warnings': validation_result.warnings
                }
            )
            
        except Exception as e:
            return ConnectorResponse(
                success=False,
                error_message=f"Press release fetch failed: {str(e)}",
                source_type=self.source_type,
                timestamp=datetime.utcnow()
            )
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        """Validate press release response data."""
        errors = []
        warnings = []
        
        # Validate required fields
        required_fields = ['entity_id', 'press_releases', 'fetch_timestamp']
        for field in required_fields:
            if field not in response_data:
                errors.append(f"Missing required field: {field}")
        
        # Validate press releases structure
        if 'press_releases' in response_data:
            releases = response_data['press_releases']
            if not isinstance(releases, list):
                errors.append("Press releases must be a list")
            else:
                for i, release in enumerate(releases):
                    if not isinstance(release, dict):
                        warnings.append(f"Press release {i} is not a dictionary")
                        continue
                    
                    # Check for required fields
                    required_fields = ['title', 'url', 'published_date']
                    for field in required_fields:
                        if field not in release:
                            warnings.append(f"Press release {i} missing field: {field}")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=response_data
        )
    
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform press release data into standardized format."""
        releases = raw_data.get('press_releases', [])
        
        # Process press releases
        processed_releases = []
        for release in releases:
            processed_release = {
                'title': DataSanitizer.sanitize_text(release.get('title', ''), max_length=500),
                'summary': DataSanitizer.sanitize_text(release.get('summary', ''), max_length=1000),
                'content': DataSanitizer.sanitize_text(release.get('content', ''), max_length=5000),
                'url': DataSanitizer.sanitize_url(release.get('url', '')),
                'published_date': release.get('published_date'),
                'source': release.get('source', ''),
                'category': release.get('category', ''),
                'event_type': self._classify_press_release(release),
                'impact_indicators': self._extract_impact_indicators(release)
            }
            processed_releases.append(processed_release)
        
        return {
            'entity_id': raw_data['entity_id'],
            'press_releases': processed_releases,
            'summary': {
                'total_releases': len(processed_releases),
                'sources_searched': raw_data.get('sources_searched', 0),
                'date_range': self._get_date_range(processed_releases),
                'event_types': self._get_event_type_distribution(processed_releases)
            },
            'data_source': self.source_type.value,
            'last_updated': raw_data['fetch_timestamp']
        }
    
    async def _scrape_company_releases(
        self,
        company_url: str,
        entity_id: str,
        cutoff_date: datetime
    ) -> List[Dict[str, Any]]:
        """Scrape press releases from company investor relations page."""
        try:
            # This is a simplified implementation
            # In practice, each company would need custom scraping logic
            response_data = await self._make_request("GET", company_url)
            
            if isinstance(response_data, dict) and 'content' in response_data:
                html_content = response_data['content']
            else:
                return []
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Generic press release extraction
            releases = []
            
            # Look for common press release patterns
            pr_links = soup.find_all('a', href=True)
            
            for link in pr_links:
                href = link.get('href', '')
                text = link.get_text(strip=True)
                
                # Simple heuristics for press release links
                if any(keyword in href.lower() for keyword in ['press', 'news', 'release', 'investor']):
                    if any(keyword in text.lower() for keyword in ['announces', 'reports', 'declares']):
                        release = {
                            'title': text,
                            'url': urljoin(company_url, href),
                            'published_date': datetime.utcnow().isoformat(),  # Placeholder
                            'source': urlparse(company_url).netloc,
                            'category': 'company_announcement'
                        }
                        releases.append(release)
            
            return releases[:10]  # Limit to prevent overload
            
        except Exception:
            return []
    
    async def _search_pr_service(
        self,
        service_url: str,
        entity_id: str,
        cutoff_date: datetime
    ) -> List[Dict[str, Any]]:
        """Search press release distribution service."""
        try:
            # This would implement specific search logic for each PR service
            # For now, return empty list as this requires service-specific implementation
            return []
            
        except Exception:
            return []
    
    def _classify_press_release(self, release: Dict[str, Any]) -> str:
        """Classify press release by event type."""
        title = release.get('title', '').lower()
        content = release.get('content', '').lower()
        
        # Simple keyword-based classification
        if any(keyword in title for keyword in ['earnings', 'quarterly', 'financial results']):
            return 'earnings_announcement'
        elif any(keyword in title for keyword in ['acquisition', 'merger', 'acquire']):
            return 'merger_acquisition'
        elif any(keyword in title for keyword in ['ceo', 'cfo', 'president', 'appoint']):
            return 'leadership_change'
        elif any(keyword in title for keyword in ['product', 'launch', 'introduce']):
            return 'product_launch'
        elif any(keyword in title for keyword in ['partnership', 'agreement', 'contract']):
            return 'partnership'
        else:
            return 'general_announcement'
    
    def _extract_impact_indicators(self, release: Dict[str, Any]) -> List[str]:
        """Extract potential impact indicators from press release."""
        title = release.get('title', '').lower()
        content = release.get('content', '').lower()
        
        indicators = []
        
        # Positive indicators
        if any(keyword in title for keyword in ['growth', 'increase', 'expansion', 'record']):
            indicators.append('positive_growth')
        
        # Financial indicators
        if any(keyword in title for keyword in ['revenue', 'profit', 'earnings']):
            indicators.append('financial_impact')
        
        # Strategic indicators
        if any(keyword in title for keyword in ['strategic', 'partnership', 'acquisition']):
            indicators.append('strategic_move')
        
        return indicators
    
    def _get_event_type_distribution(self, releases: List[Dict[str, Any]]) -> Dict[str, int]:
        """Get distribution of event types in press releases."""
        event_types = [r.get('event_type', 'unknown') for r in releases]
        
        distribution = {}
        for event_type in set(event_types):
            distribution[event_type] = event_types.count(event_type)
        
        return distribution