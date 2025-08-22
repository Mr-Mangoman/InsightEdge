# Data Ingestion Framework Documentation

## Overview

The InsightEdge data ingestion framework provides a robust, scalable foundation for collecting data from various external sources. It implements enterprise-grade patterns including circuit breakers, rate limiting, retry logic, and comprehensive data validation.

## Key Features

### 🔄 Fault Tolerance
- **Circuit Breaker Pattern**: Prevents cascading failures by temporarily stopping requests to failing services
- **Exponential Backoff Retry**: Automatically retries failed requests with increasing delays
- **Graceful Degradation**: Maintains system stability when external services are unavailable

### ⚡ Performance & Reliability
- **Rate Limiting**: Token bucket algorithm prevents API quota exhaustion
- **Connection Pooling**: Efficient HTTP connection management with aiohttp
- **Async/Await Support**: Non-blocking I/O for high throughput

### 🛡️ Data Quality
- **Multi-layer Validation**: Entity, financial, and event data validators
- **Data Sanitization**: Automatic cleaning and normalization of input data
- **Type Safety**: Pydantic models ensure data integrity

### 📊 Monitoring & Observability
- **Health Checks**: Real-time connector status monitoring
- **Detailed Logging**: Structured logging for debugging and monitoring
- **Performance Metrics**: Request timing and success rate tracking

## Architecture

### Core Components

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│  SourceConnector│    │   CircuitBreaker │    │   RateLimiter   │
│   (Abstract)    │◄──►│                  │◄──►│                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         ▲                        ▲                       ▲
         │                        │                       │
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ SEC Connector   │    │  Yahoo Finance   │    │  News Connector │
│                 │    │   Connector      │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

### Data Flow

1. **Request Initiation**: Client requests data for specific entity
2. **Rate Limiting**: Token bucket algorithm controls request frequency
3. **Circuit Breaker Check**: Verifies service health before proceeding
4. **HTTP Request**: Async HTTP call with timeout and retry logic
5. **Data Validation**: Multi-layer validation ensures data quality
6. **Data Transformation**: Standardization and normalization
7. **Response Delivery**: Structured response with metadata

## Usage Examples

### Basic Connector Implementation

```python
from src.ingestion import SourceConnector, DataSourceType, ConnectorResponse, ValidationResult

class CustomConnector(SourceConnector):
    def __init__(self):
        super().__init__(
            source_type=DataSourceType.CUSTOM_API,
            base_url="https://api.example.com",
            rate_limit_config=RateLimitConfig(requests_per_second=2.0),
            retry_config=RetryConfig(max_attempts=3),
            circuit_breaker_config=CircuitBreakerConfig(failure_threshold=5)
        )
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse:
        # Make HTTP request using built-in retry and rate limiting
        response_data = await self._make_request("GET", f"/entities/{entity_id}")
        
        # Validate response
        validation = self.validate_response(response_data)
        if not validation.is_valid:
            return ConnectorResponse(
                success=False,
                error_message=f"Validation failed: {validation.errors}",
                source_type=self.source_type,
                timestamp=datetime.utcnow()
            )
        
        # Transform and return
        transformed_data = self.transform(response_data)
        return ConnectorResponse(
            success=True,
            data=transformed_data,
            source_type=self.source_type,
            timestamp=datetime.utcnow()
        )
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        # Implement custom validation logic
        return ValidationResult(is_valid=True, data=response_data)
    
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        # Implement data transformation logic
        return raw_data
```

### Using the Connector

```python
async def main():
    connector = CustomConnector()
    
    async with connector:
        # Fetch data with automatic rate limiting and retry
        response = await connector.fetch_data("AAPL")
        
        if response.success:
            print(f"Data: {response.data}")
        else:
            print(f"Error: {response.error_message}")
        
        # Check connector health
        health = connector.get_health_info()
        print(f"Status: {health['status']}")
```

## Configuration Options

### Rate Limiting Configuration

```python
RateLimitConfig(
    requests_per_second=1.0,    # Maximum requests per second
    requests_per_minute=60,     # Maximum requests per minute
    requests_per_hour=3600,     # Maximum requests per hour
    burst_size=5                # Initial token bucket size
)
```

### Retry Configuration

```python
RetryConfig(
    max_attempts=3,             # Maximum retry attempts
    base_delay=1.0,             # Initial delay in seconds
    max_delay=60.0,             # Maximum delay in seconds
    exponential_base=2.0,       # Exponential backoff multiplier
    jitter=True                 # Add randomness to prevent thundering herd
)
```

### Circuit Breaker Configuration

```python
CircuitBreakerConfig(
    failure_threshold=5,        # Failures before opening circuit
    recovery_timeout=60,        # Seconds before attempting recovery
    expected_exception=Exception # Exception type to catch
)
```

## Data Validation

### Entity Validation

```python
from src.ingestion import EntityValidator

# Validate entity ID format
result = EntityValidator.validate_entity_id("AAPL")
if result.is_valid:
    print("Valid entity ID")
else:
    print(f"Errors: {result.errors}")

# Validate ticker symbol
result = EntityValidator.validate_ticker_symbol("AAPL")
```

### Financial Data Validation

```python
from src.ingestion import FinancialDataValidator

financial_data = {
    "revenue": 1000000,
    "net_income": 100000,
    "debt_to_equity_ratio": 0.5,
    "current_ratio": 1.2
}

result = FinancialDataValidator.validate_financial_metrics(financial_data)
if not result.is_valid:
    print(f"Validation errors: {result.errors}")
```

### Data Sanitization

```python
from src.ingestion import DataSanitizer

# Sanitize text input
clean_text = DataSanitizer.sanitize_text("  Hello\x00World  ", max_length=50)

# Sanitize numeric input
clean_number = DataSanitizer.sanitize_numeric("$1,234.56")  # Returns 1234.56

# Sanitize URL
clean_url = DataSanitizer.sanitize_url("example.com")  # Returns "https://example.com"
```

## Error Handling

### Circuit Breaker States

- **HEALTHY**: Normal operation, all requests allowed
- **DEGRADED**: Some failures detected, monitoring closely
- **CIRCUIT_OPEN**: Too many failures, blocking requests temporarily

### Common Error Scenarios

1. **Network Timeouts**: Handled by retry logic with exponential backoff
2. **Rate Limit Exceeded**: Managed by token bucket rate limiter
3. **Service Unavailable**: Circuit breaker prevents cascading failures
4. **Invalid Data**: Comprehensive validation catches data quality issues

## Performance Considerations

### Optimization Tips

1. **Connection Pooling**: Reuse HTTP connections for better performance
2. **Async Operations**: Use async/await for non-blocking I/O
3. **Batch Requests**: Group multiple entity requests when possible
4. **Caching**: Implement response caching for frequently accessed data

### Monitoring Metrics

- Request success/failure rates
- Average response times
- Circuit breaker state changes
- Rate limit token consumption
- Validation error frequencies

## Testing

### Unit Tests

The framework includes comprehensive unit tests covering:

- Circuit breaker functionality
- Rate limiting behavior
- Data validation logic
- Error handling scenarios
- Async operation patterns

Run tests with:
```bash
python -m pytest tests/test_ingestion_base.py -v
```

### Integration Testing

For integration testing with real APIs:

1. Use test API keys and sandbox environments
2. Implement mock responses for consistent testing
3. Test rate limiting with actual API quotas
4. Verify error handling with simulated failures

## Best Practices

### Connector Implementation

1. **Inherit from SourceConnector**: Use the abstract base class for consistency
2. **Implement All Abstract Methods**: Ensure fetch_data, validate_response, and transform are implemented
3. **Use Type Hints**: Provide clear type annotations for better code quality
4. **Handle Exceptions Gracefully**: Catch and convert exceptions to ConnectorResponse objects

### Configuration Management

1. **Environment Variables**: Use environment variables for API keys and URLs
2. **Configuration Classes**: Use dataclasses for structured configuration
3. **Validation**: Validate configuration parameters at startup
4. **Documentation**: Document all configuration options clearly

### Security Considerations

1. **API Key Management**: Never hardcode API keys in source code
2. **Input Sanitization**: Always sanitize and validate external data
3. **Rate Limiting**: Respect API provider rate limits to avoid blocking
4. **Error Information**: Don't expose sensitive information in error messages

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed (`pip install aiohttp pydantic`)
2. **Rate Limiting**: Check if requests are being throttled by rate limiter
3. **Circuit Breaker**: Verify circuit breaker isn't blocking requests due to previous failures
4. **Validation Failures**: Check data format and validation rules

### Debug Mode

Enable debug logging to troubleshoot issues:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Health Monitoring

Use the health check endpoint to monitor connector status:

```python
health_info = connector.get_health_info()
print(f"Status: {health_info['status']}")
print(f"Failure Count: {health_info['failure_count']}")
```

## Future Enhancements

- **Metrics Collection**: Integration with Prometheus/Grafana
- **Distributed Tracing**: OpenTelemetry support for request tracing
- **Configuration Hot-Reload**: Dynamic configuration updates without restart
- **Advanced Caching**: Redis-based response caching with TTL
- **Webhook Support**: Real-time data push notifications