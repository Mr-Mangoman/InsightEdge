# Database Models Documentation

## Overview

The InsightEdge platform uses SQLAlchemy ORM with PostgreSQL as the primary database. The schema is designed to support real-time credit scoring with comprehensive audit trails and explainability features.

## Core Models

### Entity
Represents companies or organizations being scored.

**Table:** `entities`

**Key Fields:**
- `entity_id` (Primary Key): Unique identifier for the entity
- `name`: Full legal name of the entity
- `sector`: Industry sector classification
- `ticker_symbol`: Stock ticker symbol (optional for private companies)
- `description`: Brief description of the entity
- `country`: ISO 2-letter country code

**Relationships:**
- One-to-many with `CreditScore`
- One-to-many with `Event`
- One-to-many with `Explanation`

### CreditScore
Stores historical credit scores and metadata.

**Table:** `credit_scores`

**Key Fields:**
- `id` (Primary Key): Auto-incrementing identifier
- `entity_id` (Foreign Key): Reference to scored entity
- `score`: Credit score on 0-100 scale
- `confidence`: Model confidence (0-1)
- `timestamp`: When the score was calculated
- `model_version`: Version of scoring model used
- `features_used`: JSON array of features used in calculation
- `data_sources`: JSON array of data sources used
- `processing_time_ms`: Time taken to calculate score

**Indexes:**
- `idx_credit_score_entity_timestamp`: Optimizes historical queries
- `idx_credit_score_timestamp`: Optimizes time-based queries
- `idx_credit_score_entity_score`: Optimizes score range queries

### Event
Stores processed events from unstructured sources.

**Table:** `events`

**Key Fields:**
- `event_id` (Primary Key): Unique event identifier
- `entity_id` (Foreign Key): Reference to affected entity
- `event_type`: Category of event (leadership_change, financial_event, etc.)
- `description`: Detailed event description
- `title`: Event headline or title
- `impact_score`: Quantified impact on creditworthiness (-1 to 1)
- `sentiment`: Event sentiment (positive, negative, neutral)
- `source`: Data source (news_api, sec_filing, etc.)
- `timestamp`: When the event occurred
- `processed_at`: When the event was processed by the system

**Event Types:**
- `leadership_change`: CEO, CFO, board changes
- `financial_event`: Earnings, debt restructuring, acquisitions
- `operational_event`: Product launches, regulatory issues
- `market_event`: Analyst upgrades/downgrades, contract wins/losses

### Explanation
Stores score explanations and feature contributions.

**Table:** `explanations`

**Key Fields:**
- `id` (Primary Key): Auto-incrementing identifier
- `entity_id` (Foreign Key): Reference to explained entity
- `score`: The credit score being explained
- `score_timestamp`: When the explained score was calculated
- `feature_contributions`: JSON object mapping features to SHAP values
- `top_positive_factors`: JSON array of positive contributing factors
- `top_negative_factors`: JSON array of negative contributing factors
- `recent_events_impact`: JSON array of recent events and their impact
- `trend_analysis`: JSON object with trend metrics
- `plain_language_summary`: Human-readable explanation
- `peer_comparison`: JSON object with sector comparison data
- `generated_at`: When the explanation was generated

## Database Configuration

### Connection Pooling
- **Pool Size:** 10 connections (configurable via `DB_POOL_SIZE`)
- **Max Overflow:** 20 additional connections (configurable via `DB_MAX_OVERFLOW`)
- **Pool Timeout:** 30 seconds (configurable via `DB_POOL_TIMEOUT`)
- **Pool Recycle:** 3600 seconds (configurable via `DB_POOL_RECYCLE`)

### Environment Variables
- `DATABASE_URL`: PostgreSQL connection string
- `DB_POOL_SIZE`: Connection pool size (default: 10)
- `DB_MAX_OVERFLOW`: Maximum overflow connections (default: 20)
- `DB_POOL_TIMEOUT`: Pool checkout timeout in seconds (default: 30)
- `DB_POOL_RECYCLE`: Connection recycle time in seconds (default: 3600)
- `DB_ECHO`: Enable SQL query logging (default: false)
- `DB_ECHO_POOL`: Enable connection pool logging (default: false)

## Usage Examples

### Creating Entities
```python
from src.models import Entity, db_manager

entity = Entity(
    entity_id="AAPL",
    name="Apple Inc.",
    sector="Technology",
    ticker_symbol="AAPL",
    description="Technology company specializing in consumer electronics",
    country="US"
)

with db_manager.get_session() as session:
    session.add(entity)
    session.commit()
```

### Recording Credit Scores
```python
from src.models import CreditScore
from datetime import datetime

score = CreditScore(
    entity_id="AAPL",
    score=85.5,
    confidence=0.92,
    timestamp=datetime.utcnow(),
    model_version="v1.0.0",
    features_used=["debt_to_equity_ratio", "current_ratio", "roa"],
    data_sources=["sec_edgar", "yahoo_finance"],
    processing_time_ms=250.0
)

with db_manager.get_session() as session:
    session.add(score)
    session.commit()
```

### Querying Historical Scores
```python
from src.models import CreditScore
from datetime import datetime, timedelta

# Get scores for the last 30 days
thirty_days_ago = datetime.utcnow() - timedelta(days=30)

with db_manager.get_session() as session:
    scores = session.query(CreditScore)\
        .filter(CreditScore.entity_id == "AAPL")\
        .filter(CreditScore.timestamp >= thirty_days_ago)\
        .order_by(CreditScore.timestamp.desc())\
        .all()
```

## Database Initialization

### Using the Initialization Script
```bash
# Initialize database with sample data
python -m src.models.init_db --seed

# Drop existing tables and recreate
python -m src.models.init_db --drop --seed
```

### Using Alembic Migrations
```bash
# Run migrations
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "Description of changes"
```

## Performance Considerations

### Indexing Strategy
- **Time-based queries:** Indexes on timestamp fields for historical data retrieval
- **Entity-based queries:** Composite indexes on entity_id + timestamp for efficient filtering
- **Search queries:** Indexes on frequently searched fields (name, sector, ticker_symbol)

### Partitioning (Future Enhancement)
For high-volume deployments, consider partitioning the `credit_scores` table by date range to improve query performance and maintenance operations.

### Connection Management
- Use connection pooling to manage database connections efficiently
- Monitor connection pool metrics to optimize pool size
- Implement proper session management with context managers

## Testing

Run the model tests to verify everything is working:

```bash
python scripts/test_models.py
```

This will test:
- Model imports and creation
- Database configuration
- Model relationships and methods
- Basic functionality without requiring a database connection