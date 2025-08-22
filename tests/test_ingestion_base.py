"""
Unit tests for data ingestion base classes and utilities.
"""

import asyncio
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.base import (
    SourceConnector, DataSourceType, ConnectorStatus, ConnectorResponse,
    RateLimitConfig, RetryConfig, CircuitBreakerConfig,
    CircuitBreaker, RateLimiter, DataValidator, ValidationResult
)
from src.ingestion.validators import (
    EntityValidator, FinancialDataValidator, EventDataValidator,
    SECDataValidator, DataSanitizer
)


class MockConnector(SourceConnector):
    """Mock connector for testing base functionality."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(DataSourceType.CUSTOM_API, "https://api.example.com", *args, **kwargs)
        self.fetch_data_mock = AsyncMock()
        self.validate_response_mock = MagicMock()
        self.transform_mock = MagicMock()
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        return await self.fetch_data_mock(entity_id, **kwargs)
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        return self.validate_response_mock(response_data)
    
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return self.transform_mock(raw_data)


class TestCircuitBreaker:
    """Test circuit breaker functionality."""
    
    def test_circuit_breaker_initialization(self):
        config = CircuitBreakerConfig(failure_threshold=3, recovery_timeout=30)
        breaker = CircuitBreaker(config)
        
        assert breaker.state == ConnectorStatus.HEALTHY
        assert breaker.failure_count == 0
        assert breaker.last_failure_time is None
    
    def test_circuit_breaker_success(self):
        config = CircuitBreakerConfig(failure_threshold=3)
        breaker = CircuitBreaker(config)
        
        def success_func():
            return "success"
        
        result = breaker.call(success_func)
        assert result == "success"
        assert breaker.state == ConnectorStatus.HEALTHY
        assert breaker.failure_count == 0
    
    def test_circuit_breaker_failure_progression(self):
        config = CircuitBreakerConfig(failure_threshold=3, expected_exception=ValueError)
        breaker = CircuitBreaker(config)
        
        def failing_func():
            raise ValueError("Test error")
        
        # First two failures should keep circuit closed but degraded
        for i in range(2):
            with pytest.raises(ValueError):
                breaker.call(failing_func)
            assert breaker.state == ConnectorStatus.DEGRADED
            assert breaker.failure_count == i + 1
        
        # Third failure should open the circuit
        with pytest.raises(ValueError):
            breaker.call(failing_func)
        assert breaker.state == ConnectorStatus.CIRCUIT_OPEN
        assert breaker.failure_count == 3
    
    def test_circuit_breaker_open_state(self):
        config = CircuitBreakerConfig(failure_threshold=1, recovery_timeout=60)
        breaker = CircuitBreaker(config)
        
        def failing_func():
            raise ValueError("Test error")
        
        # Trigger circuit open
        with pytest.raises(ValueError):
            breaker.call(failing_func)
        
        # Subsequent calls should fail immediately
        with pytest.raises(Exception, match="Circuit breaker is open"):
            breaker.call(lambda: "success")
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_async(self):
        config = CircuitBreakerConfig(failure_threshold=2)
        breaker = CircuitBreaker(config)
        
        async def async_success():
            return "async_success"
        
        result = await breaker.acall(async_success)
        assert result == "async_success"
        assert breaker.state == ConnectorStatus.HEALTHY


class TestRateLimiter:
    """Test rate limiter functionality."""
    
    @pytest.mark.asyncio
    async def test_rate_limiter_basic(self):
        config = RateLimitConfig(requests_per_second=2.0, burst_size=3)
        limiter = RateLimiter(config)
        
        # Should allow burst requests immediately
        for _ in range(3):
            result = await limiter.acquire()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_rate_limiter_token_replenishment(self):
        config = RateLimitConfig(requests_per_second=10.0, burst_size=1)
        limiter = RateLimiter(config)
        
        # Use up the initial token
        await limiter.acquire()
        
        # Next request should wait and succeed
        start_time = asyncio.get_event_loop().time()
        await limiter.acquire()
        end_time = asyncio.get_event_loop().time()
        
        # Should have waited approximately 0.1 seconds (1/10 requests per second)
        assert end_time - start_time >= 0.05  # Allow some tolerance


class TestDataValidator:
    """Test data validation utilities."""
    
    def test_validate_required_fields_success(self):
        data = {"field1": "value1", "field2": "value2"}
        required = ["field1", "field2"]
        
        result = DataValidator.validate_required_fields(data, required)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_required_fields_missing(self):
        data = {"field1": "value1"}
        required = ["field1", "field2"]
        
        result = DataValidator.validate_required_fields(data, required)
        assert not result.is_valid
        assert "Missing required field: field2" in result.errors
    
    def test_validate_required_fields_none_values(self):
        data = {"field1": "value1", "field2": None}
        required = ["field1", "field2"]
        
        result = DataValidator.validate_required_fields(data, required)
        assert not result.is_valid
        assert "Required field 'field2' is None" in result.errors
    
    def test_validate_data_types_success(self):
        data = {"int_field": 42, "str_field": "hello", "float_field": 3.14}
        types = {"int_field": int, "str_field": str, "float_field": float}
        
        result = DataValidator.validate_data_types(data, types)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_data_types_conversion(self):
        data = {"int_field": "42", "float_field": "3.14"}
        types = {"int_field": int, "float_field": float}
        
        result = DataValidator.validate_data_types(data, types)
        assert result.is_valid
        assert data["int_field"] == 42
        assert data["float_field"] == 3.14
        assert len(result.warnings) == 2
    
    def test_validate_ranges_success(self):
        data = {"score": 85, "percentage": 0.75}
        ranges = {"score": (0, 100), "percentage": (0, 1)}
        
        result = DataValidator.validate_ranges(data, ranges)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_ranges_failure(self):
        data = {"score": 150, "percentage": -0.5}
        ranges = {"score": (0, 100), "percentage": (0, 1)}
        
        result = DataValidator.validate_ranges(data, ranges)
        assert not result.is_valid
        assert len(result.errors) == 2


class TestEntityValidator:
    """Test entity validation."""
    
    def test_validate_entity_id_success(self):
        result = EntityValidator.validate_entity_id("AAPL")
        assert result.is_valid
        
        result = EntityValidator.validate_entity_id("PRIVATE_001")
        assert result.is_valid
    
    def test_validate_entity_id_failure(self):
        result = EntityValidator.validate_entity_id("")
        assert not result.is_valid
        
        result = EntityValidator.validate_entity_id("invalid-lowercase")
        assert not result.is_valid
        
        result = EntityValidator.validate_entity_id("A" * 51)  # Too long
        assert not result.is_valid
    
    def test_validate_ticker_symbol_success(self):
        result = EntityValidator.validate_ticker_symbol("AAPL")
        assert result.is_valid
        
        result = EntityValidator.validate_ticker_symbol("aapl")  # Should be converted to uppercase
        assert result.is_valid
        assert result.data["ticker_symbol"] == "AAPL"
        
        result = EntityValidator.validate_ticker_symbol(None)
        assert result.is_valid
    
    def test_validate_ticker_symbol_failure(self):
        result = EntityValidator.validate_ticker_symbol("AAPL123")  # Contains numbers
        assert not result.is_valid
        
        result = EntityValidator.validate_ticker_symbol("TOOLONGTICKE")  # Too long
        assert not result.is_valid


class TestFinancialDataValidator:
    """Test financial data validation."""
    
    def test_validate_financial_metrics_success(self):
        data = {
            "revenue": 1000000,
            "net_income": 100000,
            "total_assets": 5000000,
            "debt_to_equity_ratio": 0.5,
            "current_ratio": 1.2,
            "roa": 0.05
        }
        
        result = FinancialDataValidator.validate_financial_metrics(data)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_stock_price_data_success(self):
        data = {
            "open": 100.0,
            "high": 105.0,
            "low": 98.0,
            "close": 103.0,
            "volume": 1000000
        }
        
        result = FinancialDataValidator.validate_stock_price_data(data)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_stock_price_data_invalid_relationships(self):
        data = {
            "open": 100.0,
            "high": 95.0,  # High less than open
            "low": 98.0,
            "close": 103.0,
            "volume": 1000000
        }
        
        result = FinancialDataValidator.validate_stock_price_data(data)
        assert not result.is_valid
        assert any("High price" in error for error in result.errors)


class TestEventDataValidator:
    """Test event data validation."""
    
    def test_validate_event_data_success(self):
        data = {
            "event_id": "EVT_001",
            "entity_id": "AAPL",
            "event_type": "financial_event",
            "description": "Strong quarterly earnings",
            "timestamp": datetime.utcnow(),
            "impact_score": 0.3,
            "sentiment": "positive",
            "confidence": 0.85
        }
        
        result = EventDataValidator.validate_event_data(data)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_event_data_invalid_impact_score(self):
        data = {
            "event_id": "EVT_001",
            "entity_id": "AAPL",
            "event_type": "financial_event",
            "description": "Strong quarterly earnings",
            "timestamp": datetime.utcnow(),
            "impact_score": 1.5,  # Invalid range
            "sentiment": "positive"
        }
        
        result = EventDataValidator.validate_event_data(data)
        assert not result.is_valid
        assert any("Impact score must be between -1 and 1" in error for error in result.errors)


class TestDataSanitizer:
    """Test data sanitization utilities."""
    
    def test_sanitize_text(self):
        # Test control character removal
        text = "Hello\x00World\x1F"
        sanitized = DataSanitizer.sanitize_text(text)
        assert sanitized == "HelloWorld"
        
        # Test whitespace normalization
        text = "Hello    \n\n   World"
        sanitized = DataSanitizer.sanitize_text(text)
        assert sanitized == "Hello World"
        
        # Test length truncation
        text = "A" * 100
        sanitized = DataSanitizer.sanitize_text(text, max_length=50)
        assert len(sanitized) == 50
    
    def test_sanitize_numeric(self):
        # Test string conversion
        assert DataSanitizer.sanitize_numeric("123.45") == 123.45
        assert DataSanitizer.sanitize_numeric("$1,234.56") == 1234.56
        assert DataSanitizer.sanitize_numeric("50%") == 0.5
        
        # Test invalid input
        assert DataSanitizer.sanitize_numeric("invalid", default=0.0) == 0.0
        assert DataSanitizer.sanitize_numeric(None) is None
    
    def test_sanitize_url(self):
        # Test protocol addition
        assert DataSanitizer.sanitize_url("example.com") == "https://example.com"
        
        # Test valid URL passthrough
        assert DataSanitizer.sanitize_url("https://example.com") == "https://example.com"
        
        # Test invalid URL
        assert DataSanitizer.sanitize_url("not-a-url") is None
        assert DataSanitizer.sanitize_url("") is None


@pytest.mark.asyncio
class TestSourceConnector:
    """Test base source connector functionality."""
    
    async def test_connector_initialization(self):
        connector = MockConnector()
        
        assert connector.source_type == DataSourceType.CUSTOM_API
        assert connector.base_url == "https://api.example.com"
        assert connector.get_status() == ConnectorStatus.HEALTHY
    
    async def test_connector_context_manager(self):
        async with MockConnector() as connector:
            assert connector._session is not None
        
        # Session should be closed after context exit
        assert connector._session is None or connector._session.closed
    
    async def test_connector_health_info(self):
        connector = MockConnector()
        health_info = connector.get_health_info()
        
        assert health_info["source_type"] == "custom_api"
        assert health_info["status"] == "healthy"
        assert health_info["failure_count"] == 0
        assert health_info["base_url"] == "https://api.example.com"
    
    @patch('aiohttp.ClientSession.request')
    async def test_make_request_success(self, mock_request):
        # Mock successful HTTP response
        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.headers = {'content-type': 'application/json'}
        mock_response.json = AsyncMock(return_value={"data": "test"})
        
        mock_request.return_value.__aenter__.return_value = mock_response
        
        connector = MockConnector()
        await connector._ensure_session()
        
        result = await connector._make_request("GET", "/test")
        assert result == {"data": "test"}
    
    @patch('aiohttp.ClientSession.request')
    async def test_make_request_retry_on_failure(self, mock_request):
        # Mock failing then successful HTTP response
        mock_response_fail = AsyncMock()
        mock_response_fail.raise_for_status.side_effect = Exception("Network error")
        
        mock_response_success = AsyncMock()
        mock_response_success.raise_for_status = MagicMock()
        mock_response_success.headers = {'content-type': 'application/json'}
        mock_response_success.json = AsyncMock(return_value={"data": "success"})
        
        mock_request.return_value.__aenter__.side_effect = [
            mock_response_fail,
            mock_response_success
        ]
        
        # Use faster retry config for testing
        retry_config = RetryConfig(max_attempts=2, base_delay=0.01, max_delay=0.02)
        connector = MockConnector(retry_config=retry_config)
        await connector._ensure_session()
        
        result = await connector._make_request("GET", "/test")
        assert result == {"data": "success"}


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])