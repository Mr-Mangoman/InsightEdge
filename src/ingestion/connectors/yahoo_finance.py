"""
Yahoo Finance connector for fetching stock prices and financial metrics.

This connector interfaces with Yahoo Finance APIs to retrieve
stock prices, financial statements, and key metrics.
"""

import json
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from urllib.parse import urlencode

from ..base import (
    SourceConnector, DataSourceType, ConnectorResponse, ValidationResult,
    RateLimitConfig, RetryConfig, CircuitBreakerConfig
)
from ..validators import FinancialDataValidator, EntityValidator, DataSanitizer


class YahooFinanceConnector(SourceConnector):
    """
    Connector for Yahoo Finance data with enhanced Indian market support.
    
    Fetches stock prices, financial statements, and key metrics
    with proper rate limiting and error handling. Supports Indian
    stocks on NSE (.NS) and BSE (.BO) exchanges.
    """
    
    # Yahoo Finance endpoints
    BASE_URL = "https://query1.finance.yahoo.com"
    CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart"
    QUOTE_URL = "https://query1.finance.yahoo.com/v7/finance/quote"
    
    # Indian market exchanges
    INDIAN_EXCHANGES = {
        'NSE': '.NS',  # National Stock Exchange
        'BSE': '.BO'   # Bombay Stock Exchange
    }
    
    # Popular Indian stock symbols for validation
    POPULAR_INDIAN_STOCKS = {
        'RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'HINDUNILVR', 'ICICIBANK',
        'KOTAKBANK', 'BHARTIARTL', 'ITC', 'SBIN', 'BAJFINANCE', 'ASIANPAINT',
        'MARUTI', 'AXISBANK', 'LT', 'HCLTECH', 'WIPRO', 'ULTRACEMCO',
        'NESTLEIND', 'POWERGRID', 'NTPC', 'ONGC', 'TATAMOTORS', 'TECHM'
    }
    
    # Conservative rate limiting to avoid blocking
    DEFAULT_RATE_CONFIG = RateLimitConfig(
        requests_per_second=2.0,
        requests_per_minute=100,
        requests_per_hour=5000,
        burst_size=5
    )
    
    def __init__(
        self,
        rate_limit_config: Optional[RateLimitConfig] = None,
        timeout: int = 15,
        default_exchange: str = 'NSE'
    ):
        """
        Initialize Yahoo Finance connector.
        
        Args:
            rate_limit_config: Rate limiting configuration
            timeout: Request timeout in seconds
            default_exchange: Default exchange for Indian stocks ('NSE' or 'BSE')
        """
        self.default_exchange = default_exchange
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
        
        super().__init__(
            source_type=DataSourceType.YAHOO_FINANCE,
            base_url=self.BASE_URL,
            rate_limit_config=rate_limit_config or self.DEFAULT_RATE_CONFIG,
            retry_config=RetryConfig(max_attempts=3, base_delay=1.0),
            circuit_breaker_config=CircuitBreakerConfig(failure_threshold=5),
            headers=headers,
            timeout=timeout
        )
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        """
        Fetch Yahoo Finance data for a stock symbol.
        
        Args:
            entity_id: Stock ticker symbol
            **kwargs: Additional parameters:
                - data_types: List of data types to fetch 
                  ['quote', 'chart', 'financials', 'statistics']
                - period: Chart period ('1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', '10y', 'ytd', 'max')
                - interval: Chart interval ('1m', '2m', '5m', '15m', '30m', '60m', '90m', '1h', '1d', '5d', '1wk', '1mo', '3mo')
                - include_pre_post: Include pre/post market data
        
        Returns:
            ConnectorResponse with stock data
        """
        try:
            # Normalize symbol for Indian markets
            symbol = self._normalize_indian_symbol(entity_id, kwargs.get('exchange', self.default_exchange))
            
            # Validate ticker symbol
            base_symbol = symbol.replace('.NS', '').replace('.BO', '')
            ticker_validation = EntityValidator.validate_ticker_symbol(base_symbol)
            if not ticker_validation.is_valid:
                return ConnectorResponse(
                    success=False,
                    error_message=f"Invalid ticker symbol: {ticker_validation.errors}",
                    source_type=self.source_type,
                    timestamp=datetime.utcnow()
                )
            
            # Extract parameters
            data_types = kwargs.get('data_types', ['quote', 'chart'])
            period = kwargs.get('period', '1y')
            interval = kwargs.get('interval', '1d')
            include_pre_post = kwargs.get('include_pre_post', False)
            
            # Fetch different types of data
            raw_data = {
                'symbol': symbol,
                'fetch_timestamp': datetime.utcnow().isoformat()
            }
            
            if 'quote' in data_types:
                quote_data = await self._fetch_quote_data(symbol)
                raw_data['quote'] = quote_data
            
            if 'chart' in data_types:
                chart_data = await self._fetch_chart_data(symbol, period, interval, include_pre_post)
                raw_data['chart'] = chart_data
            
            if 'financials' in data_types:
                financials_data = await self._fetch_financials_data(symbol)
                raw_data['financials'] = financials_data
            
            if 'statistics' in data_types:
                statistics_data = await self._fetch_statistics_data(symbol)
                raw_data['statistics'] = statistics_data
            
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
                    'symbol': symbol,
                    'data_types': data_types,
                    'validation_warnings': validation_result.warnings
                }
            )
            
        except Exception as e:
            return ConnectorResponse(
                success=False,
                error_message=f"Yahoo Finance fetch failed: {str(e)}",
                source_type=self.source_type,
                timestamp=datetime.utcnow()
            )
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        """Validate Yahoo Finance response data."""
        errors = []
        warnings = []
        
        # Validate required fields
        if 'symbol' not in response_data:
            errors.append("Missing required field: symbol")
        
        # Validate quote data if present
        if 'quote' in response_data:
            quote_data = response_data['quote']
            if quote_data and isinstance(quote_data, dict):
                # Validate stock price data structure
                price_validation = FinancialDataValidator.validate_stock_price_data(quote_data)
                if not price_validation.is_valid:
                    warnings.extend([f"Quote validation: {error}" for error in price_validation.errors])
        
        # Validate chart data if present
        if 'chart' in response_data:
            chart_data = response_data['chart']
            if chart_data and isinstance(chart_data, dict):
                # Check for required chart fields
                result = chart_data.get('result', [])
                if not result:
                    warnings.append("Chart data is empty")
                elif isinstance(result, list) and len(result) > 0:
                    chart_result = result[0]
                    if 'timestamp' not in chart_result or 'indicators' not in chart_result:
                        warnings.append("Chart data missing required fields")
        
        # Validate financials data if present
        if 'financials' in response_data:
            financials = response_data['financials']
            if financials and isinstance(financials, dict):
                # Validate financial metrics
                financial_validation = FinancialDataValidator.validate_financial_metrics(financials)
                if not financial_validation.is_valid:
                    warnings.extend([f"Financials validation: {error}" for error in financial_validation.errors])
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=response_data
        )
    
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Yahoo Finance data into standardized format."""
        symbol = raw_data['symbol']
        
        transformed = {
            'entity_id': symbol,
            'symbol': symbol,
            'data_source': self.source_type.value,
            'last_updated': raw_data['fetch_timestamp']
        }
        
        # Transform quote data
        if 'quote' in raw_data and raw_data['quote']:
            quote = raw_data['quote']
            transformed['current_price'] = {
                'price': quote.get('regularMarketPrice'),
                'change': quote.get('regularMarketChange'),
                'change_percent': quote.get('regularMarketChangePercent'),
                'volume': quote.get('regularMarketVolume'),
                'market_cap': quote.get('marketCap'),
                'pe_ratio': quote.get('trailingPE'),
                'eps': quote.get('epsTrailingTwelveMonths'),
                'dividend_yield': quote.get('dividendYield'),
                'beta': quote.get('beta'),
                'fifty_two_week_high': quote.get('fiftyTwoWeekHigh'),
                'fifty_two_week_low': quote.get('fiftyTwoWeekLow'),
                'avg_volume': quote.get('averageVolume'),
                'market_state': quote.get('marketState'),
                'currency': quote.get('currency', 'USD')
            }
            
            # Company information
            transformed['company_info'] = {
                'name': DataSanitizer.sanitize_text(quote.get('longName', ''), max_length=255),
                'short_name': DataSanitizer.sanitize_text(quote.get('shortName', ''), max_length=100),
                'sector': DataSanitizer.sanitize_text(quote.get('sector', ''), max_length=100),
                'industry': DataSanitizer.sanitize_text(quote.get('industry', ''), max_length=100),
                'exchange': quote.get('fullExchangeName'),
                'country': quote.get('country'),
                'website': DataSanitizer.sanitize_url(quote.get('website'))
            }
        
        # Transform chart data
        if 'chart' in raw_data and raw_data['chart']:
            chart_data = raw_data['chart']
            transformed['price_history'] = self._transform_chart_data(chart_data)
        
        # Transform financials data
        if 'financials' in raw_data and raw_data['financials']:
            financials = raw_data['financials']
            transformed['financial_metrics'] = self._transform_financials_data(financials)
        
        # Transform statistics data
        if 'statistics' in raw_data and raw_data['statistics']:
            stats = raw_data['statistics']
            transformed['key_statistics'] = self._transform_statistics_data(stats)
        
        return transformed
    
    async def _fetch_quote_data(self, symbol: str) -> Dict[str, Any]:
        """Fetch current quote data for a symbol."""
        try:
            params = {
                'symbols': symbol,
                'fields': 'regularMarketPrice,regularMarketChange,regularMarketChangePercent,regularMarketVolume,marketCap,trailingPE,epsTrailingTwelveMonths,dividendYield,beta,fiftyTwoWeekHigh,fiftyTwoWeekLow,averageVolume,longName,shortName,sector,industry,fullExchangeName,country,website,marketState,currency'
            }
            
            url = f"{self.QUOTE_URL}?{urlencode(params)}"
            response_data = await self._make_request("GET", url.replace(self.BASE_URL, ""))
            
            # Extract quote data
            quote_response = response_data.get('quoteResponse', {})
            results = quote_response.get('result', [])
            
            if results and len(results) > 0:
                return results[0]
            
            return {}
            
        except Exception:
            return {}
    
    async def _fetch_chart_data(
        self,
        symbol: str,
        period: str = '1y',
        interval: str = '1d',
        include_pre_post: bool = False
    ) -> Dict[str, Any]:
        """Fetch historical chart data for a symbol."""
        try:
            params = {
                'period1': self._get_period_start_timestamp(period),
                'period2': int(datetime.utcnow().timestamp()),
                'interval': interval,
                'includePrePost': str(include_pre_post).lower(),
                'events': 'div,splits'
            }
            
            url = f"{self.CHART_URL}/{symbol}?{urlencode(params)}"
            response_data = await self._make_request("GET", url.replace(self.BASE_URL, ""))
            
            return response_data.get('chart', {})
            
        except Exception:
            return {}
    
    async def _fetch_financials_data(self, symbol: str) -> Dict[str, Any]:
        """Fetch financial statements data for a symbol."""
        try:
            # Yahoo Finance financials endpoint
            endpoint = f"/v10/finance/quoteSummary/{symbol}"
            params = {
                'modules': 'incomeStatementHistory,balanceSheetHistory,cashflowStatementHistory,financialData'
            }
            
            response_data = await self._make_request("GET", f"{endpoint}?{urlencode(params)}")
            
            quote_summary = response_data.get('quoteSummary', {})
            results = quote_summary.get('result', [])
            
            if results and len(results) > 0:
                return results[0]
            
            return {}
            
        except Exception:
            return {}
    
    async def _fetch_statistics_data(self, symbol: str) -> Dict[str, Any]:
        """Fetch key statistics data for a symbol."""
        try:
            endpoint = f"/v10/finance/quoteSummary/{symbol}"
            params = {
                'modules': 'defaultKeyStatistics,summaryDetail,price'
            }
            
            response_data = await self._make_request("GET", f"{endpoint}?{urlencode(params)}")
            
            quote_summary = response_data.get('quoteSummary', {})
            results = quote_summary.get('result', [])
            
            if results and len(results) > 0:
                return results[0]
            
            return {}
            
        except Exception:
            return {}
    
    def _transform_chart_data(self, chart_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Transform chart data into standardized format."""
        result = chart_data.get('result', [])
        if not result:
            return []
        
        chart_result = result[0]
        timestamps = chart_result.get('timestamp', [])
        indicators = chart_result.get('indicators', {})
        quote_data = indicators.get('quote', [])
        
        if not quote_data:
            return []
        
        quote = quote_data[0]
        opens = quote.get('open', [])
        highs = quote.get('high', [])
        lows = quote.get('low', [])
        closes = quote.get('close', [])
        volumes = quote.get('volume', [])
        
        price_history = []
        for i, timestamp in enumerate(timestamps):
            if i < len(opens) and i < len(highs) and i < len(lows) and i < len(closes):
                price_point = {
                    'date': datetime.fromtimestamp(timestamp).isoformat(),
                    'open': DataSanitizer.sanitize_numeric(opens[i]),
                    'high': DataSanitizer.sanitize_numeric(highs[i]),
                    'low': DataSanitizer.sanitize_numeric(lows[i]),
                    'close': DataSanitizer.sanitize_numeric(closes[i]),
                    'volume': int(volumes[i]) if i < len(volumes) and volumes[i] is not None else 0
                }
                price_history.append(price_point)
        
        return price_history
    
    def _transform_financials_data(self, financials: Dict[str, Any]) -> Dict[str, Any]:
        """Transform financials data into standardized format."""
        financial_data = financials.get('financialData', {})
        
        return {
            'revenue': self._extract_financial_value(financial_data.get('totalRevenue')),
            'gross_profit': self._extract_financial_value(financial_data.get('grossProfits')),
            'operating_income': self._extract_financial_value(financial_data.get('operatingIncome')),
            'net_income': self._extract_financial_value(financial_data.get('netIncomeToCommon')),
            'total_cash': self._extract_financial_value(financial_data.get('totalCash')),
            'total_debt': self._extract_financial_value(financial_data.get('totalDebt')),
            'total_assets': None,  # Not directly available in this endpoint
            'shareholders_equity': None,  # Not directly available in this endpoint
            'free_cash_flow': self._extract_financial_value(financial_data.get('freeCashflow')),
            'operating_cash_flow': self._extract_financial_value(financial_data.get('operatingCashflow')),
            'current_ratio': self._extract_financial_value(financial_data.get('currentRatio')),
            'debt_to_equity': self._extract_financial_value(financial_data.get('debtToEquity')),
            'return_on_assets': self._extract_financial_value(financial_data.get('returnOnAssets')),
            'return_on_equity': self._extract_financial_value(financial_data.get('returnOnEquity')),
            'profit_margins': self._extract_financial_value(financial_data.get('profitMargins')),
            'gross_margins': self._extract_financial_value(financial_data.get('grossMargins'))
        }
    
    def _transform_statistics_data(self, statistics: Dict[str, Any]) -> Dict[str, Any]:
        """Transform statistics data into standardized format."""
        key_stats = statistics.get('defaultKeyStatistics', {})
        summary_detail = statistics.get('summaryDetail', {})
        
        return {
            'market_cap': self._extract_financial_value(summary_detail.get('marketCap')),
            'enterprise_value': self._extract_financial_value(key_stats.get('enterpriseValue')),
            'trailing_pe': self._extract_financial_value(key_stats.get('trailingPE')),
            'forward_pe': self._extract_financial_value(key_stats.get('forwardPE')),
            'peg_ratio': self._extract_financial_value(key_stats.get('pegRatio')),
            'price_to_sales': self._extract_financial_value(key_stats.get('priceToSalesTrailing12Months')),
            'price_to_book': self._extract_financial_value(key_stats.get('priceToBook')),
            'enterprise_to_revenue': self._extract_financial_value(key_stats.get('enterpriseToRevenue')),
            'enterprise_to_ebitda': self._extract_financial_value(key_stats.get('enterpriseToEbitda')),
            'beta': self._extract_financial_value(key_stats.get('beta')),
            'shares_outstanding': self._extract_financial_value(key_stats.get('sharesOutstanding')),
            'float_shares': self._extract_financial_value(key_stats.get('floatShares')),
            'held_percent_insiders': self._extract_financial_value(key_stats.get('heldPercentInsiders')),
            'held_percent_institutions': self._extract_financial_value(key_stats.get('heldPercentInstitutions')),
            'short_ratio': self._extract_financial_value(key_stats.get('shortRatio')),
            'short_percent_of_float': self._extract_financial_value(key_stats.get('shortPercentOfFloat'))
        }
    
    def _extract_financial_value(self, value_dict: Union[Dict[str, Any], None]) -> Optional[float]:
        """Extract numeric value from Yahoo Finance value dictionary."""
        if not value_dict or not isinstance(value_dict, dict):
            return None
        
        raw_value = value_dict.get('raw')
        if raw_value is not None:
            return DataSanitizer.sanitize_numeric(raw_value)
        
        return None
    
    def _get_period_start_timestamp(self, period: str) -> int:
        """Get start timestamp for a given period."""
        now = datetime.utcnow()
        
        period_mapping = {
            '1d': timedelta(days=1),
            '5d': timedelta(days=5),
            '1mo': timedelta(days=30),
            '3mo': timedelta(days=90),
            '6mo': timedelta(days=180),
            '1y': timedelta(days=365),
            '2y': timedelta(days=730),
            '5y': timedelta(days=1825),
            '10y': timedelta(days=3650),
            'ytd': timedelta(days=(now - datetime(now.year, 1, 1)).days),
            'max': timedelta(days=7300)  # ~20 years
        }
        
        delta = period_mapping.get(period, timedelta(days=365))
        start_date = now - delta
        
        return int(start_date.timestamp())
    
    def _normalize_indian_symbol(self, symbol: str, exchange: str = 'NSE') -> str:
        """
        Normalize Indian stock symbol for Yahoo Finance.
        
        Args:
            symbol: Stock symbol (e.g., 'RELIANCE', 'TCS')
            exchange: Exchange ('NSE' or 'BSE')
        
        Returns:
            Normalized symbol with exchange suffix (e.g., 'RELIANCE.NS')
        """
        # Remove any existing exchange suffixes
        clean_symbol = symbol.replace('.NS', '').replace('.BO', '').upper()
        
        # Check if it's a known Indian stock
        if clean_symbol in self.POPULAR_INDIAN_STOCKS or exchange in ['NSE', 'BSE']:
            # Add appropriate exchange suffix
            if exchange.upper() == 'BSE':
                return f"{clean_symbol}.BO"
            else:
                # Default to NSE
                return f"{clean_symbol}.NS"
        
        # For non-Indian stocks, return as-is
        return clean_symbol