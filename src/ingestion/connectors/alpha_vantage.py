"""
Alpha Vantage connector optimized for Indian stock markets.

This connector provides comprehensive coverage of Indian stocks listed on
NSE (National Stock Exchange) and BSE (Bombay Stock Exchange) with
support for Indian financial data formats and market conventions.
"""

import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from urllib.parse import urlencode

from ..base import (
    SourceConnector, DataSourceType, ConnectorResponse, ValidationResult,
    RateLimitConfig, RetryConfig, CircuitBreakerConfig
)
from ..validators import FinancialDataValidator, EntityValidator, DataSanitizer


class AlphaVantageConnector(SourceConnector):
    """
    Alpha Vantage connector optimized for Indian markets.
    
    Provides access to Indian stock data from NSE and BSE exchanges
    with proper handling of Indian market conventions and data formats.
    """
    
    BASE_URL = "https://www.alphavantage.co/query"
    
    # Conservative rate limiting for free tier
    DEFAULT_RATE_CONFIG = RateLimitConfig(
        requests_per_second=0.2,  # 5 requests per minute for free tier
        requests_per_minute=5,
        requests_per_hour=25,  # Daily limit spread across hours
        burst_size=2
    )
    
    # Indian market exchanges
    INDIAN_EXCHANGES = {
        'NSE': '.NS',  # National Stock Exchange
        'BSE': '.BO'   # Bombay Stock Exchange
    }
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        rate_limit_config: Optional[RateLimitConfig] = None,
        preferred_exchange: str = 'NSE'
    ):
        """
        Initialize Alpha Vantage connector.
        
        Args:
            api_key: Alpha Vantage API key (can also be set via ALPHA_VANTAGE_API_KEY env var)
            rate_limit_config: Rate limiting configuration
            preferred_exchange: Preferred Indian exchange ('NSE' or 'BSE')
        """
        self.api_key = ALPHA_VANTAGE_API_KEY or os.getenv('ALPHA_VANTAGE_API_KEY')
        if not self.api_key:
            raise ValueError("Alpha Vantage API key is required. Set ALPHA_VANTAGE_API_KEY environment variable or pass api_key parameter.")
        
        self.preferred_exchange = preferred_exchange
        
        headers = {
            "User-Agent": "InsightEdge Indian Markets Data Collector 1.0",
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate"
        }
        
        super().__init__(
            source_type=DataSourceType.CUSTOM_API,
            base_url=self.BASE_URL,
            rate_limit_config=rate_limit_config or self.DEFAULT_RATE_CONFIG,
            retry_config=RetryConfig(max_attempts=3, base_delay=2.0),
            circuit_breaker_config=CircuitBreakerConfig(failure_threshold=3),
            headers=headers,
            timeout=30
        )
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        """
        Fetch comprehensive data for an Indian stock.
        
        Args:
            entity_id: Stock symbol (e.g., 'RELIANCE', 'TCS', 'INFY')
            **kwargs: Additional parameters:
                - data_types: List of data types ['quote', 'intraday', 'daily', 'overview', 'earnings']
                - exchange: Specific exchange ('NSE' or 'BSE')
                - interval: For intraday data ('1min', '5min', '15min', '30min', '60min')
                - outputsize: 'compact' (100 points) or 'full' (20+ years)
        
        Returns:
            ConnectorResponse with Indian stock data
        """
        try:
            # Normalize Indian stock symbol
            symbol = self._normalize_indian_symbol(entity_id, kwargs.get('exchange', self.preferred_exchange))
            
            # Extract parameters
            data_types = kwargs.get('data_types', ['quote', 'daily', 'overview'])
            interval = kwargs.get('interval', '5min')
            outputsize = kwargs.get('outputsize', 'compact')
            
            # Fetch different types of data
            raw_data = {
                'symbol': symbol,
                'original_symbol': entity_id,
                'exchange': kwargs.get('exchange', self.preferred_exchange),
                'fetch_timestamp': datetime.utcnow().isoformat()
            }
            
            # Fetch data based on requested types
            if 'quote' in data_types:
                quote_data = await self._fetch_global_quote(symbol)
                raw_data['quote'] = quote_data
            
            if 'intraday' in data_types:
                intraday_data = await self._fetch_intraday_data(symbol, interval)
                raw_data['intraday'] = intraday_data
            
            if 'daily' in data_types:
                daily_data = await self._fetch_daily_data(symbol, outputsize)
                raw_data['daily'] = daily_data
            
            if 'overview' in data_types:
                overview_data = await self._fetch_company_overview(symbol)
                raw_data['overview'] = overview_data
            
            if 'earnings' in data_types:
                earnings_data = await self._fetch_earnings_data(symbol)
                raw_data['earnings'] = earnings_data
            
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
                    'exchange': raw_data['exchange'],
                    'data_types': data_types,
                    'validation_warnings': validation_result.warnings
                }
            )
            
        except Exception as e:
            return ConnectorResponse(
                success=False,
                error_message=f"Alpha Vantage fetch failed: {str(e)}",
                source_type=self.source_type,
                timestamp=datetime.utcnow()
            )
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        """Validate Alpha Vantage response data."""
        errors = []
        warnings = []
        
        # Check for API errors
        for key, value in response_data.items():
            if isinstance(value, dict):
                if 'Error Message' in value:
                    errors.append(f"API Error in {key}: {value['Error Message']}")
                elif 'Note' in value:
                    warnings.append(f"API Note in {key}: {value['Note']}")
                elif 'Information' in value:
                    warnings.append(f"API Info in {key}: {value['Information']}")
        
        # Validate required fields
        if 'symbol' not in response_data:
            errors.append("Missing required field: symbol")
        
        # Validate quote data if present
        if 'quote' in response_data and response_data['quote']:
            quote_data = response_data['quote']
            if isinstance(quote_data, dict) and 'Global Quote' in quote_data:
                global_quote = quote_data['Global Quote']
                # Convert to format expected by financial validator
                price_data = {
                    'open': self._safe_float(global_quote.get('02. open')),
                    'high': self._safe_float(global_quote.get('03. high')),
                    'low': self._safe_float(global_quote.get('04. low')),
                    'close': self._safe_float(global_quote.get('05. price')),
                    'volume': self._safe_int(global_quote.get('06. volume'))
                }
                
                price_validation = FinancialDataValidator.validate_stock_price_data(price_data)
                if not price_validation.is_valid:
                    warnings.extend([f"Quote validation: {error}" for error in price_validation.errors])
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=response_data
        )
    
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Alpha Vantage data into standardized format."""
        symbol = raw_data['symbol']
        original_symbol = raw_data['original_symbol']
        exchange = raw_data['exchange']
        
        transformed = {
            'entity_id': original_symbol,
            'symbol': symbol,
            'exchange': exchange,
            'market': 'India',
            'currency': 'INR',
            'data_source': 'alpha_vantage',
            'last_updated': raw_data['fetch_timestamp']
        }
        
        # Transform quote data
        if 'quote' in raw_data and raw_data['quote']:
            quote_data = raw_data['quote']
            if 'Global Quote' in quote_data:
                global_quote = quote_data['Global Quote']
                transformed['current_price'] = self._transform_global_quote(global_quote)
        
        # Transform daily data
        if 'daily' in raw_data and raw_data['daily']:
            daily_data = raw_data['daily']
            transformed['price_history'] = self._transform_daily_data(daily_data)
        
        # Transform intraday data
        if 'intraday' in raw_data and raw_data['intraday']:
            intraday_data = raw_data['intraday']
            transformed['intraday_prices'] = self._transform_intraday_data(intraday_data)
        
        # Transform company overview
        if 'overview' in raw_data and raw_data['overview']:
            overview_data = raw_data['overview']
            transformed['company_info'] = self._transform_company_overview(overview_data)
        
        # Transform earnings data
        if 'earnings' in raw_data and raw_data['earnings']:
            earnings_data = raw_data['earnings']
            transformed['earnings'] = self._transform_earnings_data(earnings_data)
        
        return transformed
    
    def _normalize_indian_symbol(self, symbol: str, exchange: str) -> str:
        """Normalize Indian stock symbol for Alpha Vantage."""
        # Remove any existing exchange suffixes
        clean_symbol = symbol.replace('.NS', '').replace('.BO', '').upper()
        
        # Add appropriate exchange suffix for Alpha Vantage
        if exchange.upper() == 'NSE':
            return f"{clean_symbol}.NSE"
        elif exchange.upper() == 'BSE':
            return f"{clean_symbol}.BSE"
        else:
            # Default to NSE
            return f"{clean_symbol}.NSE"
    
    async def _fetch_global_quote(self, symbol: str) -> Dict[str, Any]:
        """Fetch real-time quote data."""
        try:
            params = {
                'function': 'GLOBAL_QUOTE',
                'symbol': symbol,
                'apikey': self.api_key
            }
            
            return await self._make_request("GET", f"?{urlencode(params)}")
            
        except Exception:
            return {}
    
    async def _fetch_intraday_data(self, symbol: str, interval: str = '5min') -> Dict[str, Any]:
        """Fetch intraday price data."""
        try:
            params = {
                'function': 'TIME_SERIES_INTRADAY',
                'symbol': symbol,
                'interval': interval,
                'apikey': self.api_key,
                'outputsize': 'compact'
            }
            
            return await self._make_request("GET", f"?{urlencode(params)}")
            
        except Exception:
            return {}
    
    async def _fetch_daily_data(self, symbol: str, outputsize: str = 'compact') -> Dict[str, Any]:
        """Fetch daily price data."""
        try:
            params = {
                'function': 'TIME_SERIES_DAILY',
                'symbol': symbol,
                'apikey': self.api_key,
                'outputsize': outputsize
            }
            
            return await self._make_request("GET", f"?{urlencode(params)}")
            
        except Exception:
            return {}
    
    async def _fetch_company_overview(self, symbol: str) -> Dict[str, Any]:
        """Fetch company overview and fundamentals."""
        try:
            params = {
                'function': 'OVERVIEW',
                'symbol': symbol,
                'apikey': self.api_key
            }
            
            return await self._make_request("GET", f"?{urlencode(params)}")
            
        except Exception:
            return {}
    
    async def _fetch_earnings_data(self, symbol: str) -> Dict[str, Any]:
        """Fetch earnings data."""
        try:
            params = {
                'function': 'EARNINGS',
                'symbol': symbol,
                'apikey': self.api_key
            }
            
            return await self._make_request("GET", f"?{urlencode(params)}")
            
        except Exception:
            return {}
    
    def _transform_global_quote(self, global_quote: Dict[str, Any]) -> Dict[str, Any]:
        """Transform global quote data."""
        return {
            'price': self._safe_float(global_quote.get('05. price')),
            'open': self._safe_float(global_quote.get('02. open')),
            'high': self._safe_float(global_quote.get('03. high')),
            'low': self._safe_float(global_quote.get('04. low')),
            'volume': self._safe_int(global_quote.get('06. volume')),
            'previous_close': self._safe_float(global_quote.get('08. previous close')),
            'change': self._safe_float(global_quote.get('09. change')),
            'change_percent': self._parse_percentage(global_quote.get('10. change percent')),
            'latest_trading_day': global_quote.get('07. latest trading day'),
            'symbol': global_quote.get('01. symbol')
        }
    
    def _transform_daily_data(self, daily_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Transform daily time series data."""
        time_series_key = None
        for key in daily_data.keys():
            if 'Time Series' in key:
                time_series_key = key
                break
        
        if not time_series_key:
            return []
        
        time_series = daily_data[time_series_key]
        price_history = []
        
        for date, data in time_series.items():
            price_point = {
                'date': date,
                'open': self._safe_float(data.get('1. open')),
                'high': self._safe_float(data.get('2. high')),
                'low': self._safe_float(data.get('3. low')),
                'close': self._safe_float(data.get('4. close')),
                'volume': self._safe_int(data.get('5. volume'))
            }
            price_history.append(price_point)
        
        # Sort by date (most recent first)
        price_history.sort(key=lambda x: x['date'], reverse=True)
        return price_history
    
    def _transform_intraday_data(self, intraday_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Transform intraday time series data."""
        time_series_key = None
        for key in intraday_data.keys():
            if 'Time Series' in key:
                time_series_key = key
                break
        
        if not time_series_key:
            return []
        
        time_series = intraday_data[time_series_key]
        intraday_prices = []
        
        for timestamp, data in time_series.items():
            price_point = {
                'timestamp': timestamp,
                'open': self._safe_float(data.get('1. open')),
                'high': self._safe_float(data.get('2. high')),
                'low': self._safe_float(data.get('3. low')),
                'close': self._safe_float(data.get('4. close')),
                'volume': self._safe_int(data.get('5. volume'))
            }
            intraday_prices.append(price_point)
        
        # Sort by timestamp (most recent first)
        intraday_prices.sort(key=lambda x: x['timestamp'], reverse=True)
        return intraday_prices
    
    def _transform_company_overview(self, overview: Dict[str, Any]) -> Dict[str, Any]:
        """Transform company overview data."""
        return {
            'name': DataSanitizer.sanitize_text(overview.get('Name', ''), max_length=255),
            'description': DataSanitizer.sanitize_text(overview.get('Description', ''), max_length=1000),
            'sector': DataSanitizer.sanitize_text(overview.get('Sector', ''), max_length=100),
            'industry': DataSanitizer.sanitize_text(overview.get('Industry', ''), max_length=100),
            'country': overview.get('Country'),
            'currency': overview.get('Currency'),
            'exchange': overview.get('Exchange'),
            'market_cap': self._safe_int(overview.get('MarketCapitalization')),
            'pe_ratio': self._safe_float(overview.get('PERatio')),
            'peg_ratio': self._safe_float(overview.get('PEGRatio')),
            'book_value': self._safe_float(overview.get('BookValue')),
            'dividend_per_share': self._safe_float(overview.get('DividendPerShare')),
            'dividend_yield': self._safe_float(overview.get('DividendYield')),
            'eps': self._safe_float(overview.get('EPS')),
            'revenue_per_share': self._safe_float(overview.get('RevenuePerShareTTM')),
            'profit_margin': self._safe_float(overview.get('ProfitMargin')),
            'operating_margin': self._safe_float(overview.get('OperatingMarginTTM')),
            'return_on_assets': self._safe_float(overview.get('ReturnOnAssetsTTM')),
            'return_on_equity': self._safe_float(overview.get('ReturnOnEquityTTM')),
            'revenue_ttm': self._safe_int(overview.get('RevenueTTM')),
            'gross_profit_ttm': self._safe_int(overview.get('GrossProfitTTM')),
            'diluted_eps_ttm': self._safe_float(overview.get('DilutedEPSTTM')),
            'quarterly_earnings_growth_yoy': self._safe_float(overview.get('QuarterlyEarningsGrowthYOY')),
            'quarterly_revenue_growth_yoy': self._safe_float(overview.get('QuarterlyRevenueGrowthYOY')),
            'analyst_target_price': self._safe_float(overview.get('AnalystTargetPrice')),
            'trailing_pe': self._safe_float(overview.get('TrailingPE')),
            'forward_pe': self._safe_float(overview.get('ForwardPE')),
            'price_to_sales_ratio': self._safe_float(overview.get('PriceToSalesRatioTTM')),
            'price_to_book_ratio': self._safe_float(overview.get('PriceToBookRatio')),
            'ev_to_revenue': self._safe_float(overview.get('EVToRevenue')),
            'ev_to_ebitda': self._safe_float(overview.get('EVToEBITDA')),
            'beta': self._safe_float(overview.get('Beta')),
            'week_52_high': self._safe_float(overview.get('52WeekHigh')),
            'week_52_low': self._safe_float(overview.get('52WeekLow')),
            'moving_average_50_day': self._safe_float(overview.get('50DayMovingAverage')),
            'moving_average_200_day': self._safe_float(overview.get('200DayMovingAverage')),
            'shares_outstanding': self._safe_int(overview.get('SharesOutstanding')),
            'shares_float': self._safe_int(overview.get('SharesFloat')),
            'shares_short': self._safe_int(overview.get('SharesShort')),
            'shares_short_prior_month': self._safe_int(overview.get('SharesShortPriorMonth')),
            'short_ratio': self._safe_float(overview.get('ShortRatio')),
            'short_percent_outstanding': self._safe_float(overview.get('ShortPercentOutstanding')),
            'short_percent_float': self._safe_float(overview.get('ShortPercentFloat')),
            'percent_insiders': self._safe_float(overview.get('PercentInsiders')),
            'percent_institutions': self._safe_float(overview.get('PercentInstitutions'))
        }
    
    def _transform_earnings_data(self, earnings: Dict[str, Any]) -> Dict[str, Any]:
        """Transform earnings data."""
        return {
            'annual_earnings': earnings.get('annualEarnings', []),
            'quarterly_earnings': earnings.get('quarterlyEarnings', [])
        }
    
    def _safe_float(self, value: Any) -> Optional[float]:
        """Safely convert value to float."""
        if value is None or value == 'None':
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None
    
    def _safe_int(self, value: Any) -> Optional[int]:
        """Safely convert value to int."""
        if value is None or value == 'None':
            return None
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return None
    
    def _parse_percentage(self, value: str) -> Optional[float]:
        """Parse percentage string to float."""
        if not value:
            return None
        try:
            # Remove % sign and convert to float
            clean_value = value.replace('%', '').strip()
            return float(clean_value)
        except (ValueError, TypeError):
            return None