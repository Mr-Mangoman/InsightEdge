"""
Database initialization and seeding utilities.
"""
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any
import logging

from .database import DatabaseManager
from .entity import Entity
from .credit_score import CreditScore
from .event import Event
from .explanation import Explanation

logger = logging.getLogger(__name__)


class DatabaseInitializer:
    """Handles database initialization and seeding."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def initialize_database(self, drop_existing: bool = False) -> None:
        """Initialize the database schema."""
        logger.info("Initializing database", drop_existing=drop_existing)
        
        if drop_existing:
            self.db_manager.drop_tables()
        
        self.db_manager.create_tables()
        logger.info("Database initialization completed")
    
    def seed_sample_data(self) -> None:
        """Seed the database with sample data for development and testing."""
        logger.info("Seeding database with sample data")
        
        with self.db_manager.get_session() as session:
            # Create sample entities
            entities = self._create_sample_entities()
            session.add_all(entities)
            session.commit()
            
            # Create sample credit scores
            credit_scores = self._create_sample_credit_scores(entities)
            session.add_all(credit_scores)
            session.commit()
            
            # Create sample events
            events = self._create_sample_events(entities)
            session.add_all(events)
            session.commit()
            
            # Create sample explanations
            explanations = self._create_sample_explanations(entities, credit_scores)
            session.add_all(explanations)
            session.commit()
        
        logger.info("Sample data seeding completed")
    
    def _create_sample_entities(self) -> List[Entity]:
        """Create sample entities for testing."""
        return [
            Entity(
                entity_id="AAPL",
                name="Apple Inc.",
                sector="Technology",
                ticker_symbol="AAPL",
                description="Technology company specializing in consumer electronics",
                country="US"
            ),
            Entity(
                entity_id="MSFT",
                name="Microsoft Corporation",
                sector="Technology",
                ticker_symbol="MSFT",
                description="Software and cloud computing company",
                country="US"
            ),
            Entity(
                entity_id="JPM",
                name="JPMorgan Chase & Co.",
                sector="Financial Services",
                ticker_symbol="JPM",
                description="Investment banking and financial services company",
                country="US"
            ),
            Entity(
                entity_id="TSLA",
                name="Tesla, Inc.",
                sector="Automotive",
                ticker_symbol="TSLA",
                description="Electric vehicle and clean energy company",
                country="US"
            ),
            Entity(
                entity_id="PRIVATE_001",
                name="Acme Manufacturing Corp",
                sector="Manufacturing",
                ticker_symbol=None,
                description="Private manufacturing company",
                country="US"
            )
        ]
    
    def _create_sample_credit_scores(self, entities: List[Entity]) -> List[CreditScore]:
        """Create sample credit scores with historical data."""
        scores = []
        base_time = datetime.utcnow()
        
        # Score patterns for different entities
        score_patterns = {
            "AAPL": {"base": 85, "volatility": 5},
            "MSFT": {"base": 88, "volatility": 3},
            "JPM": {"base": 75, "volatility": 8},
            "TSLA": {"base": 65, "volatility": 15},
            "PRIVATE_001": {"base": 70, "volatility": 10}
        }
        
        for entity in entities:
            pattern = score_patterns.get(entity.entity_id, {"base": 70, "volatility": 10})
            
            # Create 30 days of historical scores
            for i in range(30):
                timestamp = base_time - timedelta(days=29-i)
                
                # Simulate score variation
                import random
                score_variation = random.uniform(-pattern["volatility"], pattern["volatility"])
                score = max(0, min(100, pattern["base"] + score_variation))
                
                scores.append(CreditScore(
                    entity_id=entity.entity_id,
                    score=round(score, 2),
                    confidence=random.uniform(0.8, 0.95),
                    timestamp=timestamp,
                    model_version="v1.0.0",
                    features_used=[
                        "debt_to_equity_ratio",
                        "current_ratio",
                        "roa",
                        "revenue_growth",
                        "price_momentum"
                    ],
                    data_sources=["sec_edgar", "yahoo_finance"],
                    processing_time_ms=random.uniform(100, 500)
                ))
        
        return scores
    
    def _create_sample_events(self, entities: List[Entity]) -> List[Event]:
        """Create sample events for testing."""
        events = []
        base_time = datetime.utcnow()
        
        sample_events_data = [
            {
                "entity_id": "AAPL",
                "event_type": "financial_event",
                "title": "Apple Reports Strong Q4 Earnings",
                "description": "Apple Inc. reported quarterly earnings that exceeded analyst expectations",
                "impact_score": 0.3,
                "sentiment": "positive",
                "source": "news_api",
                "keywords": "earnings,revenue,profit",
                "risk_factors": "market_performance"
            },
            {
                "entity_id": "TSLA",
                "event_type": "leadership_change",
                "title": "Tesla Announces New CFO",
                "description": "Tesla Inc. announced the appointment of a new Chief Financial Officer",
                "impact_score": 0.1,
                "sentiment": "neutral",
                "source": "press_release",
                "keywords": "cfo,leadership,appointment",
                "risk_factors": "management_stability"
            },
            {
                "entity_id": "JPM",
                "event_type": "regulatory_event",
                "title": "JPMorgan Faces Regulatory Review",
                "description": "Federal regulators announced a review of JPMorgan's lending practices",
                "impact_score": -0.2,
                "sentiment": "negative",
                "source": "regulatory_filing",
                "keywords": "regulation,review,compliance",
                "risk_factors": "regulatory_compliance"
            }
        ]
        
        for i, event_data in enumerate(sample_events_data):
            events.append(Event(
                event_id=f"EVT_{i+1:03d}",
                entity_id=event_data["entity_id"],
                event_type=event_data["event_type"],
                title=event_data["title"],
                description=event_data["description"],
                impact_score=event_data["impact_score"],
                sentiment=event_data["sentiment"],
                confidence=0.85,
                source=event_data["source"],
                source_url=f"https://example.com/news/{i+1}",
                timestamp=base_time - timedelta(days=i+1),
                processed_at=base_time - timedelta(days=i+1, hours=-1),
                keywords=event_data["keywords"],
                risk_factors=event_data["risk_factors"]
            ))
        
        return events
    
    def _create_sample_explanations(self, entities: List[Entity], credit_scores: List[CreditScore]) -> List[Explanation]:
        """Create sample explanations for testing."""
        explanations = []
        
        # Get the latest score for each entity
        latest_scores = {}
        for score in credit_scores:
            if (score.entity_id not in latest_scores or 
                score.timestamp > latest_scores[score.entity_id].timestamp):
                latest_scores[score.entity_id] = score
        
        for entity in entities:
            if entity.entity_id in latest_scores:
                score = latest_scores[entity.entity_id]
                
                explanations.append(Explanation(
                    entity_id=entity.entity_id,
                    score=score.score,
                    score_timestamp=score.timestamp,
                    feature_contributions={
                        "debt_to_equity_ratio": -0.15,
                        "current_ratio": 0.25,
                        "roa": 0.30,
                        "revenue_growth": 0.20,
                        "price_momentum": 0.10,
                        "sector_performance": 0.05
                    },
                    top_positive_factors=["current_ratio", "roa", "revenue_growth"],
                    top_negative_factors=["debt_to_equity_ratio"],
                    recent_events_impact=[
                        {
                            "event_id": "EVT_001",
                            "impact": 0.3,
                            "description": "Strong earnings report"
                        }
                    ],
                    trend_analysis={
                        "7_day_change": 2.5,
                        "30_day_change": 1.8,
                        "volatility": 0.12
                    },
                    plain_language_summary=f"The credit score of {score.score:.1f} for {entity.name} is driven primarily by strong profitability metrics and healthy liquidity ratios. Recent positive earnings results have contributed to score improvement.",
                    peer_comparison={
                        "sector_average": 75.2,
                        "percentile": 85,
                        "rank": 2
                    },
                    generated_at=datetime.utcnow(),
                    model_version="v1.0.0",
                    explanation_type="standard",
                    confidence=0.92,
                    completeness_score=0.88
                ))
        
        return explanations


def init_database(drop_existing: bool = False, seed_data: bool = False) -> None:
    """Initialize database with optional data seeding."""
    db_manager = DatabaseManager()
    initializer = DatabaseInitializer(db_manager)
    
    try:
        initializer.initialize_database(drop_existing=drop_existing)
        
        if seed_data:
            initializer.seed_sample_data()
        
        logger.info("Database initialization completed successfully")
        
    except Exception as e:
        logger.error("Database initialization failed", error=str(e))
        raise
    finally:
        asyncio.run(db_manager.close())


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Initialize InsightEdge database")
    parser.add_argument("--drop", action="store_true", help="Drop existing tables")
    parser.add_argument("--seed", action="store_true", help="Seed with sample data")
    
    args = parser.parse_args()
    
    init_database(drop_existing=args.drop, seed_data=args.seed)