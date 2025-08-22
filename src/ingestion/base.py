"""
Abstract base classes and utilities for data ingestion framework.
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Union, TypeVar, Generic
from urllib.parse import urljoin

import aiohttp
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

T = TypeVar('T')


class DataSourceType(Enum):
    """Enumeration of supported data source types."""
    SEC_EDGAR = "sec_edgar"
    YAHOO_FINANCE = "yahoo_finance"
    NEWS_RSS = "news_rss"
    PRESS_RELEASE = "press_release"
    CUSTOM_API = "custom_api"


class ConnectorStatus(Enum):
    """Status of a data source connector."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"
    CIRCUIT_OPEN = "circuit_open"


@dataclass
class RateLimitConfig:
    """Configuration for rate limiting."""
    requests_per_second: float = 1.0
    requests_per_minute: int = 60
    requests_per_hour: int = 3600
    burst_size: int = 5


@dataclass
class RetryConfig:
    """Configuration for retry logic."""
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker pattern."""
    failure_threshold: int = 5
    recovery_timeout: int = 60
    expected_exception: type = Exception


class ValidationResult(BaseModel):
    """Result of data validation."""
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    data: Optional[Dict[str, Any]] = None


class ConnectorResponse(BaseModel, Generic[T]):
    """Standardized response from data connectors."""
    success: bool
    data: Optional[T] = None
    error_message: Optional[str] = None
    source_type: DataSourceType
    timestamp: datetime
    metadata: Dict[str, Any] = {}
    
    class Config:
        arbitrary_types_allowed = True


class CircuitBreaker:
    """Circuit breaker implementation for fault tolerance."""
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = ConnectorStatus.HEALTHY
    
    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        if self.state == ConnectorStatus.CIRCUIT_OPEN:
            if self._should_attempt_reset():
                self.state = ConnectorStatus.DEGRADED
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except self.config.expected_exception as e:
            self._on_failure()
            raise e
    
    async def acall(self, func, *args, **kwargs):
        """Execute async function with circuit breaker protection."""
        if self.state == ConnectorStatus.CIRCUIT_OPEN:
            if self._should_attempt_reset():
                self.state = ConnectorStatus.DEGRADED
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except self.config.expected_exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt to reset."""
        if self.last_failure_time is None:
            return True
        
        time_since_failure = datetime.utcnow() - self.last_failure_time
        return time_since_failure.total_seconds() >= self.config.recovery_timeout
    
    def _on_success(self):
        """Handle successful operation."""
        self.failure_count = 0
        self.state = ConnectorStatus.HEALTHY
    
    def _on_failure(self):
        """Handle failed operation."""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.config.failure_threshold:
            self.state = ConnectorStatus.CIRCUIT_OPEN
        else:
            self.state = ConnectorStatus.DEGRADED


class RateLimiter:
    """Rate limiter implementation with token bucket algorithm."""
    
    def __init__(self, config: RateLimitConfig):
        self.config = config
        self.tokens = config.burst_size
        self.last_update = time.time()
    
    async def acquire(self) -> bool:
        """Acquire a token for rate limiting."""
        now = time.time()
        time_passed = now - self.last_update
        
        # Add tokens based on time passed
        tokens_to_add = time_passed * self.config.requests_per_second
        self.tokens = min(self.config.burst_size, self.tokens + tokens_to_add)
        self.last_update = now
        
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        
        # Calculate wait time
        wait_time = (1 - self.tokens) / self.config.requests_per_second
        await asyncio.sleep(wait_time)
        self.tokens = 0
        return True


class DataValidator:
    """Utility class for data validation."""
    
    @staticmethod
    def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> ValidationResult:
        """Validate that required fields are present."""
        errors = []
        warnings = []
        
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
            elif data[field] is None:
                errors.append(f"Required field '{field}' is None")
            elif isinstance(data[field], str) and not data[field].strip():
                errors.append(f"Required field '{field}' is empty")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=data
        )
    
    @staticmethod
    def validate_data_types(data: Dict[str, Any], type_mapping: Dict[str, type]) -> ValidationResult:
        """Validate data types of fields."""
        errors = []
        warnings = []
        
        for field, expected_type in type_mapping.items():
            if field in data and data[field] is not None:
                if not isinstance(data[field], expected_type):
                    try:
                        # Try to convert the type
                        data[field] = expected_type(data[field])
                        warnings.append(f"Converted field '{field}' to {expected_type.__name__}")
                    except (ValueError, TypeError):
                        errors.append(f"Field '{field}' should be {expected_type.__name__}, got {type(data[field]).__name__}")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=data
        )
    
    @staticmethod
    def validate_ranges(data: Dict[str, Any], range_mapping: Dict[str, tuple]) -> ValidationResult:
        """Validate that numeric fields are within specified ranges."""
        errors = []
        warnings = []
        
        for field, (min_val, max_val) in range_mapping.items():
            if field in data and data[field] is not None:
                value = data[field]
                if isinstance(value, (int, float)):
                    if value < min_val or value > max_val:
                        errors.append(f"Field '{field}' value {value} is outside range [{min_val}, {max_val}]")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            data=data
        )


class SourceConnector(ABC):
    """
    Abstract base class for all data source connectors.
    
    This class provides the foundation for implementing specific data source
    connectors with built-in retry logic, circuit breaker pattern, rate limiting,
    and data validation capabilities.
    """
    
    def __init__(
        self,
        source_type: DataSourceType,
        base_url: str,
        rate_limit_config: Optional[RateLimitConfig] = None,
        retry_config: Optional[RetryConfig] = None,
        circuit_breaker_config: Optional[CircuitBreakerConfig] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: int = 30
    ):
        self.source_type = source_type
        self.base_url = base_url.rstrip('/')
        self.headers = headers or {}
        self.timeout = timeout
        
        # Initialize configurations with defaults
        self.rate_limit_config = rate_limit_config or RateLimitConfig()
        self.retry_config = retry_config or RetryConfig()
        self.circuit_breaker_config = circuit_breaker_config or CircuitBreakerConfig()
        
        # Initialize components
        self.rate_limiter = RateLimiter(self.rate_limit_config)
        self.circuit_breaker = CircuitBreaker(self.circuit_breaker_config)
        
        # Session management
        self._session: Optional[aiohttp.ClientSession] = None
        
        logger.info(f"Initialized {self.__class__.__name__} for {source_type.value}")
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self._ensure_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    async def _ensure_session(self):
        """Ensure HTTP session is available."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            self._session = aiohttp.ClientSession(
                headers=self.headers,
                timeout=timeout
            )
    
    async def close(self):
        """Close HTTP session and cleanup resources."""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None
    
    @abstractmethod
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        """
        Fetch data for a specific entity.
        
        Args:
            entity_id: Unique identifier for the entity
            **kwargs: Additional parameters specific to the data source
            
        Returns:
            ConnectorResponse containing the fetched data
        """
        pass
    
    @abstractmethod
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        """
        Validate the response data from the external source.
        
        Args:
            response_data: Raw response data from the external API
            
        Returns:
            ValidationResult indicating if the data is valid
        """
        pass
    
    @abstractmethod
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform raw data into standardized format.
        
        Args:
            raw_data: Raw data from the external source
            
        Returns:
            Transformed data in standardized format
        """
        pass
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Make HTTP request with retry logic and rate limiting.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (will be joined with base_url)
            params: Query parameters
            data: Request body data
            **kwargs: Additional arguments for aiohttp request
            
        Returns:
            Response data as dictionary
            
        Raises:
            Exception: If request fails after all retries
        """
        await self._ensure_session()
        url = urljoin(self.base_url + '/', endpoint.lstrip('/'))
        
        async def _request():
            await self.rate_limiter.acquire()
            
            async with self._session.request(
                method=method,
                url=url,
                params=params,
                json=data,
                **kwargs
            ) as response:
                response.raise_for_status()
                
                content_type = response.headers.get('content-type', '')
                if 'application/json' in content_type:
                    return await response.json()
                else:
                    text_content = await response.text()
                    return {'content': text_content, 'content_type': content_type}
        
        return await self._retry_with_backoff(_request)
    
    async def _retry_with_backoff(self, func):
        """
        Execute function with exponential backoff retry logic.
        
        Args:
            func: Async function to execute
            
        Returns:
            Result of the function
            
        Raises:
            Exception: If all retry attempts fail
        """
        last_exception = None
        
        for attempt in range(self.retry_config.max_attempts):
            try:
                return await self.circuit_breaker.acall(func)
            except Exception as e:
                last_exception = e
                
                if attempt == self.retry_config.max_attempts - 1:
                    logger.error(f"All retry attempts failed for {self.__class__.__name__}: {e}")
                    break
                
                # Calculate delay with exponential backoff
                delay = min(
                    self.retry_config.base_delay * (self.retry_config.exponential_base ** attempt),
                    self.retry_config.max_delay
                )
                
                # Add jitter to prevent thundering herd
                if self.retry_config.jitter:
                    import random
                    delay *= (0.5 + random.random() * 0.5)
                
                logger.warning(f"Attempt {attempt + 1} failed for {self.__class__.__name__}: {e}. Retrying in {delay:.2f}s")
                await asyncio.sleep(delay)
        
        raise last_exception
    
    def get_status(self) -> ConnectorStatus:
        """Get current status of the connector."""
        return self.circuit_breaker.state
    
    def get_health_info(self) -> Dict[str, Any]:
        """Get detailed health information about the connector."""
        return {
            'source_type': self.source_type.value,
            'status': self.get_status().value,
            'failure_count': self.circuit_breaker.failure_count,
            'last_failure_time': self.circuit_breaker.last_failure_time.isoformat() if self.circuit_breaker.last_failure_time else None,
            'rate_limit_tokens': self.rate_limiter.tokens,
            'base_url': self.base_url
        }