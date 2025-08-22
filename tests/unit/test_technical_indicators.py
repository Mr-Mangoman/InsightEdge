"""
Unit tests for Technical Indicator Engine.

Tests all technical indicator calculations, API integration, and normalization functionality.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock
import aiohttp

from src.processing.technical_indicators import (
    TechnicalIndicatorEngine,
    PriceData,
    IndicatorResult,
    IndicatorType
)


class TestTechnicalIndicatorEngine:
    """Test suite for TechnicalIndicatorEngine class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.engine = TechnicalIndicatorEngine(alpha_vantage_api_key="test_key")
        
        # Create sample price data for testing
        self.sample_price_data = self._create_sample_price_data()
    
    def _create_sample_price_data(self, days: int = 60) -> list[PriceData]:
        """Create sample price data for testing."""
        price_data = []
        base_date = datetime.now() - timedelta(days=days)
        base_price = 100.0
        
        for i in range(days):
            # Simulate realistic price movement
            price_change = np.random.normal(0, 0.02)  # 2% daily volatility
            base_price *= (1 + price_change)
            
            # Ensure high >= close >= low and open is reasonable
            close = base_price
            high = close * (1 + abs(np.random.normal(0, 0.01)))
            low = close * (1 - abs(np.random.normal(0, 0.01)))
            open_price = low + (high - low) * np.random.random()
            
            price_data.append(PriceData(
                symbol="TEST",
                timestamp=base_date + timedelta(days=i),
                open_price=open_price,
                high_price=high,
                low_price=low,
                close_price=close,
                volume=int(np.random.uniform(100000, 1000000)),
                adjusted_close=close
            ))
        
        return price_data
    
    def test_engine_initialization(self):
        """Test engine initialization with API key."""
        engine = TechnicalIndicatorEngine(alpha_vantage_api_key="test_key")
        assert engine.api_key == "test_key"
        assert engine.base_url == "https://www.alphavantage.co/query"
    
    def test_engine_initialization_no_api_key(self):
        """Test engine initialization without API key raises error."""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="Alpha Vantage API key is required"):
                TechnicalIndicatorEngine()
    
    def test_engine_initialization_from_env(self):
        """Test engine initialization from environment variable."""
        with patch.dict('os.environ', {'ALPHA_VANTAGE_API_KEY': 'env_key'}):
            engine = TechnicalIndicatorEngine()
            assert engine.api_key == "env_key"
    
    @pytest.mark.asyncio
    async def test_fetch_price_data_success(self):
        """Test successful price data fetching from Alpha Vantage API."""
        mock_response_data = {
            "Time Series (Daily)": {
                "2024-01-01": {
                    "1. open": "100.00",
                    "2. high": "105.00",
                    "3. low": "99.00",
                    "4. close": "103.00",
                    "5. adjusted close": "103.00",
                    "6. volume": "1000000"
                },
                "2024-01-02": {
                    "1. open": "103.00",
                    "2. high": "107.00",
                    "3. low": "102.00",
                    "4. close": "106.00",
                    "5. adjusted close": "106.00",
                    "6. volume": "1200000"
                }
            }
        }
        
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value=mock_response_data)
            mock_get.return_value.__aenter__.return_value = mock_response
            
            price_data = await self.engine.fetch_price_data("TEST")
            
            assert len(price_data) == 2
            assert price_data[0].symbol == "TEST"
            assert price_data[0].close_price == 103.0
            assert price_data[1].close_price == 106.0
            # Check that data is sorted by date (oldest first)
            assert price_data[0].timestamp < price_data[1].timestamp
    
    @pytest.mark.asyncio
    async def test_fetch_price_data_api_error(self):
        """Test handling of API errors."""
        mock_response_data = {
            "Error Message": "Invalid API call"
        }
        
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value=mock_response_data)
            mock_get.return_value.__aenter__.return_value = mock_response
            
            with pytest.raises(Exception, match="Alpha Vantage API Error"):
                await self.engine.fetch_price_data("INVALID")
    
    @pytest.mark.asyncio
    async def test_fetch_price_data_rate_limit(self):
        """Test handling of API rate limits."""
        mock_response_data = {
            "Note": "Thank you for using Alpha Vantage! Our standard API call frequency is 5 calls per minute"
        }
        
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value=mock_response_data)
            mock_get.return_value.__aenter__.return_value = mock_response
            
            with pytest.raises(Exception, match="Alpha Vantage API Limit"):
                await self.engine.fetch_price_data("TEST")
    
    def test_calculate_all_indicators_insufficient_data(self):
        """Test error handling with insufficient data."""
        short_data = self.sample_price_data[:10]  # Only 10 data points
        
        with pytest.raises(ValueError, match="Insufficient data"):
            self.engine.calculate_all_indicators(short_data)
    
    def test_calculate_all_indicators_success(self):
        """Test successful calculation of all indicators."""
        indicators = self.engine.calculate_all_indicators(self.sample_price_data)
        
        # Check that we have indicators from all categories
        categories = set(indicator.indicator_type for indicator in indicators.values())
        expected_categories = {IndicatorType.MOMENTUM, IndicatorType.VOLATILITY, IndicatorType.TREND}
        assert categories == expected_categories
        
        # Check specific indicators exist
        expected_indicators = [
            'rsi_14', 'roc_10', 'momentum_20', 'macd',
            'atr_14', 'bollinger_width', 'volatility_20',
            'sma_20_deviation', 'ma_crossover', 'ema_12_trend'
        ]
        
        for indicator_name in expected_indicators:
            assert indicator_name in indicators
            assert indicators[indicator_name].value is not None
    
    def test_price_data_to_dataframe(self):
        """Test conversion of price data to DataFrame."""
        df = self.engine._price_data_to_dataframe(self.sample_price_data)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == len(self.sample_price_data)
        assert list(df.columns) == ['open', 'high', 'low', 'close', 'volume', 'adjusted_close']
        assert df.index.name == 'timestamp'
    
    def test_calculate_rsi(self):
        """Test RSI calculation."""
        # Create test data with known pattern
        prices = pd.Series([44, 44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.85, 46.08, 45.89,
                           46.03, 46.83, 46.69, 46.45, 46.59, 46.3, 46.28, 46.28, 46.00, 46.03])
        
        rsi = self.engine._calculate_rsi(prices, period=14)
        
        # RSI should be between 0 and 100
        assert 0 <= rsi <= 100
        assert not np.isnan(rsi)
    
    def test_calculate_roc(self):
        """Test Rate of Change calculation."""
        prices = pd.Series([100, 102, 104, 103, 105, 107, 106, 108, 110, 109, 111])
        
        roc = self.engine._calculate_roc(prices, period=10)
        
        # ROC should be (111 - 100) / 100 * 100 = 11%
        assert abs(roc - 11.0) < 0.1
    
    def test_calculate_momentum(self):
        """Test momentum calculation."""
        prices = pd.Series([100, 102, 104, 103, 105])
        
        momentum = self.engine._calculate_momentum(prices, period=3)
        
        # Momentum should be 105 - 102 = 3
        assert momentum == 3.0
    
    def test_calculate_macd(self):
        """Test MACD calculation."""
        # Create trending price data
        prices = pd.Series(range(100, 150))  # Upward trend
        
        macd_line, macd_signal, macd_histogram = self.engine._calculate_macd(prices)
        
        assert not np.isnan(macd_line)
        assert not np.isnan(macd_signal)
        assert not np.isnan(macd_histogram)
        
        # In an uptrend, MACD line should be positive
        assert macd_line > 0
    
    def test_calculate_atr(self):
        """Test Average True Range calculation."""
        # Create DataFrame with high, low, close data
        data = {
            'high': [105, 107, 106, 108, 110],
            'low': [99, 102, 103, 105, 107],
            'close': [103, 106, 104, 107, 109]
        }
        df = pd.DataFrame(data)
        
        atr = self.engine._calculate_atr(df, period=3)
        
        assert not np.isnan(atr)
        assert atr > 0  # ATR should always be positive
    
    def test_calculate_bollinger_bands(self):
        """Test Bollinger Bands calculation."""
        # Create price series with some volatility
        prices = pd.Series([100 + np.sin(i/5) * 5 for i in range(30)])
        
        upper, middle, lower = self.engine._calculate_bollinger_bands(prices)
        
        assert not np.isnan(upper)
        assert not np.isnan(middle)
        assert not np.isnan(lower)
        assert upper > middle > lower
    
    def test_calculate_historical_volatility(self):
        """Test historical volatility calculation."""
        # Create price series with known volatility
        np.random.seed(42)  # For reproducible results
        prices = pd.Series([100 * (1 + np.random.normal(0, 0.02)) for _ in range(30)])
        
        volatility = self.engine._calculate_historical_volatility(prices, period=20)
        
        assert not np.isnan(volatility)
        assert volatility > 0
        # Should be roughly around 0.02 * sqrt(252) ≈ 0.32
        assert 0.1 < volatility < 1.0
    
    def test_calculate_confidence_score(self):
        """Test confidence score calculation."""
        # Create DataFrame with good quality data
        good_data = pd.DataFrame({
            'open': [100, 101, 102],
            'high': [105, 106, 107],
            'low': [99, 100, 101],
            'close': [103, 104, 105],
            'volume': [1000000, 1100000, 1200000]
        })
        
        confidence = self.engine._calculate_confidence_score(good_data, 3)
        assert confidence > 0.8  # Should be high confidence
        
        # Create DataFrame with poor quality data
        poor_data = pd.DataFrame({
            'open': [100, np.nan, 102],
            'high': [100, 101, 102],  # Same as open/close (anomaly)
            'low': [100, 101, 102],
            'close': [100, 101, 102],
            'volume': [0, 0, 1200000]  # Zero volume days
        })
        
        confidence = self.engine._calculate_confidence_score(poor_data, 3)
        assert confidence < 0.5  # Should be low confidence
    
    def test_rsi_interpretations(self):
        """Test RSI interpretation ranges."""
        assert "Overbought" in self.engine._interpret_rsi(75)
        assert "Oversold" in self.engine._interpret_rsi(25)
        assert "Bullish momentum" in self.engine._interpret_rsi(60)
        assert "Bearish momentum" in self.engine._interpret_rsi(40)
    
    def test_roc_interpretations(self):
        """Test Rate of Change interpretation ranges."""
        assert "Strong positive momentum" in self.engine._interpret_roc(15)
        assert "Moderate positive momentum" in self.engine._interpret_roc(5)
        assert "Neutral momentum" in self.engine._interpret_roc(0)
        assert "Moderate negative momentum" in self.engine._interpret_roc(-5)
        assert "Strong negative momentum" in self.engine._interpret_roc(-15)
    
    def test_volatility_interpretations(self):
        """Test volatility interpretation ranges."""
        assert "Very high volatility" in self.engine._interpret_volatility(0.5)
        assert "High volatility" in self.engine._interpret_volatility(0.3)
        assert "Moderate volatility" in self.engine._interpret_volatility(0.2)
        assert "Low volatility" in self.engine._interpret_volatility(0.1)
    
    def test_normalize_indicators_for_scoring(self):
        """Test indicator normalization for ML model input."""
        # Create sample indicators
        indicators = {
            'rsi_14': IndicatorResult(
                name="RSI", value=70.0, indicator_type=IndicatorType.MOMENTUM,
                description="", interpretation="", calculation_date=datetime.now(),
                lookback_period=14, confidence_score=1.0
            ),
            'roc_10': IndicatorResult(
                name="ROC", value=5.0, indicator_type=IndicatorType.MOMENTUM,
                description="", interpretation="", calculation_date=datetime.now(),
                lookback_period=10, confidence_score=1.0
            ),
            'volatility_20': IndicatorResult(
                name="Volatility", value=0.25, indicator_type=IndicatorType.VOLATILITY,
                description="", interpretation="", calculation_date=datetime.now(),
                lookback_period=20, confidence_score=1.0
            )
        }
        
        normalized = self.engine.normalize_indicators_for_scoring(indicators)
        
        # Check that all values are between 0 and 1
        for value in normalized.values():
            assert 0 <= value <= 1
        
        # Check specific normalizations
        assert normalized['rsi_14'] == 0.7  # 70/100
        assert 0 < normalized['roc_10'] < 1  # Should be normalized percentage
        assert 0 < normalized['volatility_20'] <= 1  # Should be capped volatility
    
    def test_normalize_indicators_missing_values(self):
        """Test normalization with missing indicator values."""
        indicators = {
            'rsi_14': IndicatorResult(
                name="RSI", value=None, indicator_type=IndicatorType.MOMENTUM,
                description="", interpretation="", calculation_date=datetime.now(),
                lookback_period=14, confidence_score=0.0
            )
        }
        
        normalized = self.engine.normalize_indicators_for_scoring(indicators)
        
        # Missing values should be normalized to neutral (0.5)
        assert normalized['rsi_14'] == 0.5


class TestPriceData:
    """Test suite for PriceData dataclass."""
    
    def test_price_data_creation(self):
        """Test creation of PriceData object."""
        price_data = PriceData(
            symbol="AAPL",
            timestamp=datetime.now(),
            open_price=150.0,
            high_price=155.0,
            low_price=149.0,
            close_price=153.0,
            volume=1000000,
            adjusted_close=153.0
        )
        
        assert price_data.symbol == "AAPL"
        assert price_data.open_price == 150.0
        assert price_data.high_price == 155.0
        assert price_data.low_price == 149.0
        assert price_data.close_price == 153.0
        assert price_data.volume == 1000000
        assert price_data.adjusted_close == 153.0
    
    def test_price_data_optional_adjusted_close(self):
        """Test PriceData with optional adjusted_close."""
        price_data = PriceData(
            symbol="AAPL",
            timestamp=datetime.now(),
            open_price=150.0,
            high_price=155.0,
            low_price=149.0,
            close_price=153.0,
            volume=1000000
        )
        
        assert price_data.adjusted_close is None


class TestIndicatorResult:
    """Test suite for IndicatorResult dataclass."""
    
    def test_indicator_result_creation(self):
        """Test creation of IndicatorResult object."""
        result = IndicatorResult(
            name="RSI",
            value=65.5,
            indicator_type=IndicatorType.MOMENTUM,
            description="Relative Strength Index",
            interpretation="Bullish momentum",
            calculation_date=datetime.now(),
            lookback_period=14,
            confidence_score=0.95
        )
        
        assert result.name == "RSI"
        assert result.value == 65.5
        assert result.indicator_type == IndicatorType.MOMENTUM
        assert result.description == "Relative Strength Index"
        assert result.interpretation == "Bullish momentum"
        assert result.lookback_period == 14
        assert result.confidence_score == 0.95