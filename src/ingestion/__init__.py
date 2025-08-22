"""
Data Ingestion Framework

This module provides the foundation for ingesting data from various external sources
including SEC EDGAR, Yahoo Finance, news APIs, and other financial data providers.

The framework includes:
- Abstract base classes for data source connectors
- Built-in retry logic with exponential backoff
- Circuit breaker pattern for fault tolerance
- Rate limiting with token bucket algorithm
- Comprehensive data validation and sanitization
- Standardized response formats
"""

from .base import (
    SourceConnector,
    DataSourceType,
    ConnectorStatus,
    ConnectorResponse,
    RateLimitConfig,
    RetryConfig,
    CircuitBreakerConfig,
    CircuitBreaker,
    RateLimiter,
    DataValidator,
    ValidationResult
)

from .validators import (
    EntityValidator,
    FinancialDataValidator,
    EventDataValidator,
    SECDataValidator,
    DataSanitizer
)

__all__ = [
    # Base classes and enums
    "SourceConnector",
    "DataSourceType",
    "ConnectorStatus",
    "ConnectorResponse",
    "ValidationResult",
    
    # Configuration classes
    "RateLimitConfig",
    "RetryConfig", 
    "CircuitBreakerConfig",
    
    # Utility classes
    "CircuitBreaker",
    "RateLimiter",
    "DataValidator",
    
    # Validators
    "EntityValidator",
    "FinancialDataValidator",
    "EventDataValidator",
    "SECDataValidator",
    "DataSanitizer"
]