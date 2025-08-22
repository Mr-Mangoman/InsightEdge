"""
Test script to verify database models are working correctly.
"""

import sys
import os
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_model_imports():
    """Test that all models can be imported successfully."""
    print("Testing model imports...")
    
    try:
        from src.models import (
            Base, BaseModel, TimestampMixin,
            Entity, CreditScore, Event, Explanation,
            DatabaseManager, DatabaseConfig
        )
        print("✓ All models imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False


def test_model_creation():
    """Test creating model instances."""
    print("Testing model instance creation...")
    
    try:
        from src.models import Entity, CreditScore, Event, Explanation
        
        # Test Entity creation
        entity = Entity(
            entity_id="TEST_001",
            name="Test Company Inc.",
            sector="Technology",
            ticker_symbol="TEST",
            description="A test company",
            country="US"
        )
        print(f"✓ Entity created: {entity}")
        
        # Test CreditScore creation
        score = CreditScore(
            entity_id="TEST_001",
            score=75.5,
            confidence=0.92,
            timestamp=datetime.utcnow(),
            model_version="v1.0.0",
            features_used=["debt_ratio", "revenue_growth"],
            data_sources=["sec_edgar", "yahoo_finance"],
            processing_time_ms=250.0
        )
        print(f"✓ CreditScore created: {score}")
        
        # Test Event creation
        event = Event(
            event_id="EVT_001",
            entity_id="TEST_001",
            event_type="financial_event",
            description="Test earnings announcement",
            title="Strong Q4 Earnings",
            impact_score=0.3,
            sentiment="positive",
            confidence=0.85,
            source="news_api",
            source_url="https://example.com/news/1",
            timestamp=datetime.utcnow(),
            processed_at=datetime.utcnow(),
            keywords="earnings,revenue,profit",
            risk_factors="market_performance"
        )
        print(f"✓ Event created: {event}")
        
        # Test Explanation creation
        explanation = Explanation(
            entity_id="TEST_001",
            score=75.5,
            score_timestamp=datetime.utcnow(),
            feature_contributions={
                "debt_ratio": -0.1,
                "revenue_growth": 0.3,
                "current_ratio": 0.2
            },
            top_positive_factors=["revenue_growth", "current_ratio"],
            top_negative_factors=["debt_ratio"],
            recent_events_impact=[{
                "event_id": "EVT_001",
                "impact": 0.3,
                "description": "Strong earnings"
            }],
            trend_analysis={
                "7_day_change": 2.1,
                "30_day_change": 5.3,
                "volatility": 0.08
            },
            plain_language_summary="The score reflects strong revenue growth offset by higher debt levels.",
            peer_comparison={
                "sector_average": 72.0,
                "percentile": 75,
                "rank": 3
            },
            generated_at=datetime.utcnow(),
            model_version="v1.0.0",
            explanation_type="standard",
            confidence=0.88,
            completeness_score=0.92
        )
        print(f"✓ Explanation created: {explanation}")
        
        return True
        
    except Exception as e:
        print(f"✗ Model creation failed: {e}")
        return False


def test_database_config():
    """Test database configuration."""
    print("Testing database configuration...")
    
    try:
        from src.models import DatabaseConfig, DatabaseManager
        
        config = DatabaseConfig()
        print(f"✓ Database URL: {config.database_url}")
        print(f"✓ Pool size: {config.pool_size}")
        print(f"✓ Max overflow: {config.max_overflow}")
        
        # Test manager creation (without connecting)
        manager = DatabaseManager(config)
        print("✓ DatabaseManager created successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Database configuration test failed: {e}")
        return False


def test_model_relationships():
    """Test model relationships and methods."""
    print("Testing model relationships and methods...")
    
    try:
        from src.models import Entity, CreditScore
        
        # Create entity
        entity = Entity(
            entity_id="REL_TEST",
            name="Relationship Test Corp",
            sector="Testing",
            ticker_symbol="RTC"
        )
        
        # Test to_dict method
        entity_dict = entity.to_dict()
        print(f"✓ Entity to_dict: {list(entity_dict.keys())}")
        
        # Test __repr__ method
        entity_repr = repr(entity)
        print(f"✓ Entity repr: {entity_repr[:50]}...")
        
        return True
        
    except Exception as e:
        print(f"✗ Relationship test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🧪 Testing InsightEdge Database Models")
    print("=" * 40)
    
    tests = [
        test_model_imports,
        test_model_creation,
        test_database_config,
        test_model_relationships
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
            print()  # Add spacing between tests
        except Exception as e:
            print(f"✗ Test {test.__name__} crashed: {e}")
            print()
    
    print("=" * 40)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! Models are working correctly.")
        return 0
    else:
        print("❌ Some tests failed. Check the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())