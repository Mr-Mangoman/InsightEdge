"""
Demonstration of the data ingestion framework.

This script shows how to use the abstract base classes and utilities
to create a simple data source connector.
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion import (
    SourceConnector, DataSourceType, ConnectorResponse, ValidationResult,
    RateLimitConfig, RetryConfig, CircuitBreakerConfig,
    EntityValidator, FinancialDataValidator, DataSanitizer
)


class DemoConnector(SourceConnector):
    """
    Demo connector that simulates fetching financial data.
    
    This connector demonstrates the key features of the ingestion framework:
    - Rate limiting
    - Retry logic with exponential backoff
    - Circuit breaker pattern
    - Data validation and transformation
    """
    
    def __init__(self):
        # Configure with demo-friendly settings
        rate_config = RateLimitConfig(requests_per_second=2.0, burst_size=3)
        retry_config = RetryConfig(max_attempts=3, base_delay=0.5, max_delay=2.0)
        circuit_config = CircuitBreakerConfig(failure_threshold=3, recovery_timeout=10)
        
        super().__init__(
            source_type=DataSourceType.CUSTOM_API,
            base_url="https://demo-api.example.com",
            rate_limit_config=rate_config,
            retry_config=retry_config,
            circuit_breaker_config=circuit_config,
            headers={"User-Agent": "InsightEdge-Demo/1.0"}
        )
    
    async def fetch_data(self, entity_id: str, **kwargs) -> ConnectorResponse[Dict[str, Any]]:
        """Fetch demo financial data for an entity."""
        print(f"📡 Fetching data for entity: {entity_id}")
        
        try:
            # Simulate API call (in real implementation, this would make HTTP request)
            await asyncio.sleep(0.1)  # Simulate network delay
            
            # Generate mock financial data
            mock_data = self._generate_mock_data(entity_id)
            
            # Validate the response
            validation_result = self.validate_response(mock_data)
            if not validation_result.is_valid:
                return ConnectorResponse(
                    success=False,
                    error_message=f"Validation failed: {validation_result.errors}",
                    source_type=self.source_type,
                    timestamp=datetime.utcnow()
                )
            
            # Transform the data
            transformed_data = self.transform(mock_data)
            
            return ConnectorResponse(
                success=True,
                data=transformed_data,
                source_type=self.source_type,
                timestamp=datetime.utcnow(),
                metadata={
                    "validation_warnings": validation_result.warnings,
                    "processing_time_ms": 100
                }
            )
            
        except Exception as e:
            return ConnectorResponse(
                success=False,
                error_message=str(e),
                source_type=self.source_type,
                timestamp=datetime.utcnow()
            )
    
    def validate_response(self, response_data: Dict[str, Any]) -> ValidationResult:
        """Validate the response data."""
        print("🔍 Validating response data...")
        
        # Validate entity information
        entity_validation = EntityValidator.validate_entity_id(response_data.get("entity_id", ""))
        if not entity_validation.is_valid:
            return entity_validation
        
        # Validate financial metrics
        financial_validation = FinancialDataValidator.validate_financial_metrics(response_data)
        if not financial_validation.is_valid:
            return financial_validation
        
        return ValidationResult(
            is_valid=True,
            warnings=entity_validation.warnings + financial_validation.warnings,
            data=response_data
        )
    
    def transform(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform raw data into standardized format."""
        print("🔄 Transforming data...")
        
        # Sanitize text fields
        transformed = {
            "entity_id": raw_data["entity_id"],
            "name": DataSanitizer.sanitize_text(raw_data.get("name", ""), max_length=255),
            "sector": DataSanitizer.sanitize_text(raw_data.get("sector", ""), max_length=100),
            "financial_metrics": {}
        }
        
        # Sanitize and normalize financial metrics
        financial_fields = ["revenue", "net_income", "total_assets", "debt_to_equity_ratio", "current_ratio"]
        for field in financial_fields:
            if field in raw_data:
                transformed["financial_metrics"][field] = DataSanitizer.sanitize_numeric(
                    raw_data[field], default=0.0
                )
        
        # Add metadata
        transformed["last_updated"] = datetime.utcnow().isoformat()
        transformed["data_source"] = self.source_type.value
        
        return transformed
    
    def _generate_mock_data(self, entity_id: str) -> Dict[str, Any]:
        """Generate mock financial data for demonstration."""
        import random
        
        # Mock data based on entity_id
        mock_companies = {
            "AAPL": {"name": "Apple Inc.", "sector": "Technology"},
            "MSFT": {"name": "Microsoft Corporation", "sector": "Technology"},
            "JPM": {"name": "JPMorgan Chase & Co.", "sector": "Financial Services"},
            "TSLA": {"name": "Tesla, Inc.", "sector": "Automotive"}
        }
        
        company_info = mock_companies.get(entity_id, {
            "name": f"Company {entity_id}",
            "sector": "Unknown"
        })
        
        return {
            "entity_id": entity_id,
            "name": company_info["name"],
            "sector": company_info["sector"],
            "revenue": random.uniform(1000000, 100000000),
            "net_income": random.uniform(50000, 10000000),
            "total_assets": random.uniform(5000000, 500000000),
            "debt_to_equity_ratio": random.uniform(0.1, 2.0),
            "current_ratio": random.uniform(0.5, 3.0),
            "timestamp": datetime.utcnow().isoformat()
        }


async def demo_basic_usage():
    """Demonstrate basic connector usage."""
    print("🚀 Starting Data Ingestion Framework Demo")
    print("=" * 50)
    
    # Create connector instance
    connector = DemoConnector()
    
    # Test entities
    entities = ["AAPL", "MSFT", "JPM", "TSLA", "INVALID_ID"]
    
    async with connector:
        print(f"📊 Connector Status: {connector.get_status().value}")
        print(f"🏥 Health Info: {connector.get_health_info()}")
        print()
        
        for entity_id in entities:
            print(f"Processing entity: {entity_id}")
            print("-" * 30)
            
            try:
                # Fetch data with rate limiting
                response = await connector.fetch_data(entity_id)
                
                if response.success:
                    print(f"✅ Success! Retrieved data for {entity_id}")
                    print(f"   Company: {response.data.get('name', 'Unknown')}")
                    print(f"   Sector: {response.data.get('sector', 'Unknown')}")
                    print(f"   Revenue: ${response.data.get('financial_metrics', {}).get('revenue', 0):,.2f}")
                    
                    if response.metadata.get("validation_warnings"):
                        print(f"   ⚠️  Warnings: {response.metadata['validation_warnings']}")
                else:
                    print(f"❌ Failed to fetch data for {entity_id}: {response.error_message}")
                
            except Exception as e:
                print(f"💥 Exception occurred: {e}")
            
            print()
    
    print("✨ Demo completed!")


async def demo_error_handling():
    """Demonstrate error handling and circuit breaker."""
    print("\n🔧 Testing Error Handling and Circuit Breaker")
    print("=" * 50)
    
    # Create connector with aggressive circuit breaker for demo
    class FailingConnector(DemoConnector):
        def __init__(self):
            super().__init__()
            self.call_count = 0
        
        async def fetch_data(self, entity_id: str, **kwargs):
            self.call_count += 1
            if self.call_count <= 3:  # First 3 calls fail
                raise Exception(f"Simulated failure #{self.call_count}")
            return await super().fetch_data(entity_id, **kwargs)
    
    connector = FailingConnector()
    
    async with connector:
        for i in range(5):
            try:
                print(f"Attempt {i+1}:")
                response = await connector.fetch_data("TEST")
                print(f"  ✅ Success: {response.success}")
            except Exception as e:
                print(f"  ❌ Error: {e}")
            
            print(f"  📊 Status: {connector.get_status().value}")
            print()


async def demo_validation():
    """Demonstrate data validation capabilities."""
    print("\n🔍 Testing Data Validation")
    print("=" * 30)
    
    # Test entity validation
    print("Entity ID Validation:")
    test_ids = ["AAPL", "invalid-id", "", "A" * 51]
    for test_id in test_ids:
        result = EntityValidator.validate_entity_id(test_id)
        status = "✅" if result.is_valid else "❌"
        print(f"  {status} '{test_id}': {result.errors or 'Valid'}")
    
    print("\nFinancial Data Validation:")
    test_data = {
        "revenue": "1,000,000",  # String with commas
        "net_income": -50000,    # Negative (valid)
        "debt_to_equity_ratio": 150,  # Out of typical range
        "invalid_field": "not_a_number"
    }
    
    result = FinancialDataValidator.validate_financial_metrics(test_data)
    print(f"  Valid: {result.is_valid}")
    if result.errors:
        print(f"  Errors: {result.errors}")
    if result.warnings:
        print(f"  Warnings: {result.warnings}")


async def main():
    """Run all demonstrations."""
    await demo_basic_usage()
    await demo_error_handling()
    await demo_validation()


if __name__ == "__main__":
    asyncio.run(main())