"""
Indian financial news connector for market-specific news sources.

This connector focuses on Indian financial news sources including
Economic Times, Business Standard, Moneycontrol, and other Indian
financial publications.
"""

import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from urllib.parse import urljoin, urlparse

from ..base import (
    SourceConnector, DataSourceType, ConnectorResponse, ValidationResult,
    RateLimitConfig, RetryConfig, CircuitBreakerConfig
)
from ..validators import EventDataValidator, DataSanitizer


class IndianNewsConnector(SourceConnector):
    """
    Connector for Indian financial news sources.
    
    Fetches news from major Indian financial publications and
    provides market-specific context and analysis.
    """
    
    # Major Indian financial news RSS feeds
    INDIAN_NEWS_FEEDS = [
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",  # ET Markets
        "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",  # ET Stocks
        "https://www.business-standard.com/rss/markets-106.rss",  # BS Markets
        "https://www.business-standard.com/rss/companies-101.rss",  # BS Companies
        "https://www.moneycontrol.com/rss/results.xml",  # Moneycontrol Results
        "https://www.moneycontrol.com/rss/marketreports.xml",  # Moneycontrol Market Reports
        "https://www.livemint.com/rss/markets",  # Mint Markets
        "https://www.livemint.com/rss/companies",  # Mint Companies
        "https://feeds.feedburner.com/ndtvprofit-latest",  # NDTV Profit
        "https://www.financialexpress.com/market/rss/"  # Financial Express Markets
    ]
    
    # Indian market-specific keywords
    INDIAN_MARKET_KEYWORDS = {
        'exchanges': ['nse', 'bse', 'sensex', 'nifty', 'nifty50', 'banknifty'],
        'regulators': ['sebi', 'rbi', 'irdai', 'pfrda'],
        'sectors': ['it', 'pharma', 'banking', 'fmcg', 'auto', 'metals', 'realty', 'energy'],
        'indices': ['sensex', 'nifty', 'banknifty', 'niftymidcap', 'niftysmallcap'],
        'events': ['budget', 'rbi policy', 'monetary policy', 'gst', 'demonetization', 'ipo', 'fpo']
    }
    
    DEFAULT_RATE_CONFIG = RateLimitConfig(
        requests_per_second=0.5,  # Conservative for Indian news sites
        requests_per_minute=25,
        requests_per_hour=1000,
        burst_size=2
    )
    
    def __init__(
        self,
        news_feeds: Optional[List[str]] = None,
        rate_limit_config: Optional[RateLimitConfig] = None
    ):
        """
        Initialize Indian News connector.
        
        Args:
            news_feeds: List of Indian news RSS feeds to monitor
            rate_limit_config: Rate limiting configuration
        """
        self.news_feeds = news_feeds or self.INDIAN_NEWS_FEEDS
        
        headers = {
            "User-Agent": "InsightEdge Indian Markets News Aggregator 1.0",
            "Accept": "application/rss+xml, application/xml, text/xml, text/html, */*",
            "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
            "Accept-Encoding": "gzip, deflate"
        }
        
        super().__init__(
            source_type=DataSourceType.NEWS_RSS,
            base_url="",  # Will use full URLs for RSS feeds
            rate_limit_config=rate_limit_config or self.DEFAULT_RATE_CONFIG,
            retry_config=RetryConfig(max_attempts=3, base_delay=2.0),
            circuit_breaker_config=CircuitBreakerConfig(failure_threshold=3),
            headers=headers,
            timeout=25
        )
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        """
        Fetch Indian financial news for a company or topic.
        
        Args:
            entity_id: Indian stock symbol (e.g., 'RELIANCE', 'TCS') or topic
            **kwargs: Additional parameters:
                - max_articles: Maximum number of articles to return (default: 30)
                - hours_back: How many hours back to search (default: 48)
                - include_hindi: Include Hindi language sources (default: False)
                - sectors: Specific sectors to focus on
                - market_focus: Focus on market-moving news (default: True)
        
        Returns:
            ConnectorResponse with Indian financial news
        """
        try:
            max_articles = kwargs.get('max_articles', 30)
            hours_back = kwargs.get('hours_back', 48)
            include_hindi = kwargs.get('include_hindi', False)
            sectors = kwargs.get('sectors', [])
            market_focus = kwargs.get('market_focus', True)
            
            # Build Indian market-specific search terms
            search_terms = self._build_indian_search_terms(entity_id, sectors)
            
            # Fetch articles from Indian news sources
            all_articles = []
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
            
            for feed_url in self.news_feeds:
                try:
                    articles = await self._fetch_indian_news_articles(
                        feed_url, search_terms, cutoff_time, market_focus
                    )
                    all_articles.extend(articles)
                except Exception:
                    # Continue with other feeds if one fails
                    continue
            
            # Sort by relevance and publication date
            all_articles.sort(key=lambda x: (x.get('relevance_score', 0), x.get('published_date', '')), reverse=True)
            filtered_articles = all_articles[:max_articles]
            
            raw_data = {
                'entity_id': entity_id,
                'search_terms': search_terms,
                'articles': filtered_articles,
                'market_context': self._analyze_market_context(filtered_articles),
                'total_sources': len(self.news_feeds),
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
                    'sources_used': len(self.news_feeds),
                    'market_context': raw_data['market_context'],
                    'validation_warnings': validation_result.warnings
                }
            )
            
        except Exception as e:
            return ConnectorResponse(
                success=False,
                error_message=f"Indian news fetch failed: {str(e)}",
                source_type=self.source_type,
                timestamp=datetime.utcnow()
            )
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        """Validate Indian news response data."""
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
        """Transform Indian news data into standardized format."""
        articles = raw_data.get('articles', [])
        
        # Process articles with Indian market context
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
                'indian_market_context': self._extract_indian_context(article),
                'sector_tags': self._extract_sector_tags(article),
                'market_impact': self._assess_market_impact(article)
            }
            processed_articles.append(processed_article)
        
        return {
            'entity_id': raw_data['entity_id'],
            'search_terms': raw_data['search_terms'],
            'articles': processed_articles,
            'market_context': raw_data.get('market_context', {}),
            'summary': {
                'total_articles': len(processed_articles),
                'sources_count': raw_data.get('total_sources', 0),
                'date_range': self._get_date_range(processed_articles),
                'sentiment_distribution': self._get_sentiment_distribution(processed_articles),
                'sector_distribution': self._get_sector_distribution(processed_articles),
                'market_impact_summary': self._get_market_impact_summary(processed_articles)
            },
            'data_source': 'indian_financial_news',
            'last_updated': raw_data['fetch_timestamp']
        }
    
    def _build_indian_search_terms(self, entity_id: str, sectors: List[str]) -> List[str]:
        """Build search terms specific to Indian markets."""
        search_terms = [entity_id.upper()]
        
        # Add common variations for Indian stocks
        if entity_id.upper() in ['RELIANCE', 'RIL']:
            search_terms.extend(['RELIANCE', 'RIL', 'Reliance Industries'])
        elif entity_id.upper() in ['TCS', 'TATA CONSULTANCY']:
            search_terms.extend(['TCS', 'Tata Consultancy Services', 'TATA CONSULTANCY'])
        elif entity_id.upper() in ['INFY', 'INFOSYS']:
            search_terms.extend(['INFY', 'Infosys', 'INFOSYS'])
        elif entity_id.upper() in ['HDFCBANK', 'HDFC BANK']:
            search_terms.extend(['HDFC Bank', 'HDFCBANK', 'HDFC'])
        
        # Add sector-specific terms
        if sectors:
            search_terms.extend(sectors)
        
        return search_terms
    
    async def _fetch_indian_news_articles(
        self,
        feed_url: str,
        search_terms: List[str],
        cutoff_time: datetime,
        market_focus: bool = True
    ) -> List[Dict[str, Any]]:
        """Fetch articles from Indian news RSS feed."""
        try:
            # Use the same RSS parsing logic as the base NewsConnector
            # but with Indian market-specific enhancements
            from .news_connector import NewsConnector
            
            # Create a temporary NewsConnector instance for RSS parsing
            temp_connector = NewsConnector()
            articles = await temp_connector._fetch_rss_articles(feed_url, search_terms, cutoff_time)
            
            # Enhance articles with Indian market context
            enhanced_articles = []
            for article in articles:
                # Add Indian market-specific scoring
                indian_relevance = self._calculate_indian_market_relevance(article, search_terms)
                if indian_relevance > 0 or not market_focus:
                    article['indian_market_relevance'] = indian_relevance
                    article['market_context'] = self._extract_indian_context(article)
                    enhanced_articles.append(article)
            
            return enhanced_articles
            
        except Exception:
            return []
    
    def _calculate_indian_market_relevance(self, article: Dict[str, Any], search_terms: List[str]) -> float:
        """Calculate relevance score specific to Indian markets."""
        title = article.get('title', '').lower()
        description = article.get('description', '').lower()
        
        score = 0.0
        
        # Base relevance from search terms
        for term in search_terms:
            term_lower = term.lower()
            title_matches = len(re.findall(re.escape(term_lower), title))
            desc_matches = len(re.findall(re.escape(term_lower), description))
            score += title_matches * 3.0 + desc_matches * 1.0
        
        # Boost for Indian market keywords
        for category, keywords in self.INDIAN_MARKET_KEYWORDS.items():
            for keyword in keywords:
                if keyword in title or keyword in description:
                    if category == 'exchanges':
                        score += 2.0
                    elif category == 'indices':
                        score += 1.5
                    elif category == 'regulators':
                        score += 1.0
                    else:
                        score += 0.5
        
        # Boost for financial terms
        financial_terms = ['earnings', 'results', 'profit', 'revenue', 'growth', 'ipo', 'dividend', 'buyback']
        for term in financial_terms:
            if term in title or term in description:
                score += 1.0
        
        return min(score, 15.0)  # Cap at 15.0
    
    def _extract_indian_context(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """Extract Indian market-specific context from article."""
        title = article.get('title', '').lower()
        description = article.get('description', '').lower()
        
        context = {
            'exchanges_mentioned': [],
            'indices_mentioned': [],
            'regulators_mentioned': [],
            'sectors_mentioned': [],
            'events_mentioned': []
        }
        
        # Extract mentioned exchanges, indices, etc.
        for category, keywords in self.INDIAN_MARKET_KEYWORDS.items():
            mentioned = []
            for keyword in keywords:
                if keyword in title or keyword in description:
                    mentioned.append(keyword)
            
            if category == 'exchanges':
                context['exchanges_mentioned'] = mentioned
            elif category == 'indices':
                context['indices_mentioned'] = mentioned
            elif category == 'regulators':
                context['regulators_mentioned'] = mentioned
            elif category == 'sectors':
                context['sectors_mentioned'] = mentioned
            elif category == 'events':
                context['events_mentioned'] = mentioned
        
        return context
    
    def _extract_sector_tags(self, article: Dict[str, Any]) -> List[str]:
        """Extract sector tags from article content."""
        title = article.get('title', '').lower()
        description = article.get('description', '').lower()
        
        sectors = []
        sector_keywords = {
            'banking': ['bank', 'banking', 'hdfc', 'icici', 'sbi', 'axis'],
            'it': ['it', 'software', 'tech', 'tcs', 'infosys', 'wipro', 'hcl'],
            'pharma': ['pharma', 'drug', 'medicine', 'healthcare', 'cipla', 'drreddy'],
            'auto': ['auto', 'car', 'vehicle', 'maruti', 'tata motors', 'mahindra'],
            'fmcg': ['fmcg', 'consumer', 'unilever', 'itc', 'nestle'],
            'metals': ['steel', 'metal', 'mining', 'tata steel', 'jsw'],
            'energy': ['oil', 'gas', 'energy', 'power', 'ongc', 'ntpc', 'powergrid'],
            'telecom': ['telecom', 'mobile', 'bharti', 'airtel', 'jio']
        }
        
        for sector, keywords in sector_keywords.items():
            for keyword in keywords:
                if keyword in title or keyword in description:
                    if sector not in sectors:
                        sectors.append(sector)
                    break
        
        return sectors
    
    def _assess_market_impact(self, article: Dict[str, Any]) -> str:
        """Assess potential market impact of the article."""
        title = article.get('title', '').lower()
        description = article.get('description', '').lower()
        
        # High impact indicators
        high_impact_terms = [
            'rbi policy', 'budget', 'rate cut', 'rate hike', 'monetary policy',
            'sebi', 'regulation', 'ban', 'approval', 'merger', 'acquisition',
            'ipo', 'results', 'earnings', 'profit warning', 'guidance'
        ]
        
        # Medium impact indicators
        medium_impact_terms = [
            'quarterly results', 'dividend', 'buyback', 'expansion',
            'new product', 'partnership', 'contract', 'order'
        ]
        
        for term in high_impact_terms:
            if term in title or term in description:
                return 'high'
        
        for term in medium_impact_terms:
            if term in title or term in description:
                return 'medium'
        
        return 'low'
    
    def _analyze_market_context(self, articles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze overall market context from articles."""
        if not articles:
            return {}
        
        # Count mentions of key market elements
        exchange_mentions = {}
        index_mentions = {}
        sector_mentions = {}
        
        for article in articles:
            context = article.get('market_context', {})
            
            for exchange in context.get('exchanges_mentioned', []):
                exchange_mentions[exchange] = exchange_mentions.get(exchange, 0) + 1
            
            for index in context.get('indices_mentioned', []):
                index_mentions[index] = index_mentions.get(index, 0) + 1
            
            for sector in context.get('sectors_mentioned', []):
                sector_mentions[sector] = sector_mentions.get(sector, 0) + 1
        
        return {
            'most_mentioned_exchanges': sorted(exchange_mentions.items(), key=lambda x: x[1], reverse=True)[:3],
            'most_mentioned_indices': sorted(index_mentions.items(), key=lambda x: x[1], reverse=True)[:3],
            'most_mentioned_sectors': sorted(sector_mentions.items(), key=lambda x: x[1], reverse=True)[:5],
            'total_articles_analyzed': len(articles)
        }
    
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
    
    def _get_sector_distribution(self, articles: List[Dict[str, Any]]) -> Dict[str, int]:
        """Get sector distribution of articles."""
        sector_counts = {}
        
        for article in articles:
            sectors = article.get('sector_tags', [])
            for sector in sectors:
                sector_counts[sector] = sector_counts.get(sector, 0) + 1
        
        return sector_counts
    
    def _get_market_impact_summary(self, articles: List[Dict[str, Any]]) -> Dict[str, int]:
        """Get market impact summary of articles."""
        impacts = [a.get('market_impact', 'low') for a in articles]
        
        return {
            'high': impacts.count('high'),
            'medium': impacts.count('medium'),
            'low': impacts.count('low')
        }