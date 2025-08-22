# Credit Intelligence Platform

A comprehensive credit scoring and risk assessment platform that combines machine learning models, real-time data ingestion, and explainable AI to provide accurate credit risk evaluations.

## Features

- **Machine Learning Engine**: Ensemble model combining XGBoost and Logistic Regression
- **Real-time Data Ingestion**: Multiple data source connectors (SEC EDGAR, Yahoo Finance, News APIs)
- **Explainable AI**: SHAP-based feature contribution analysis with plain-language explanations
- **Alert System**: Configurable alerts for score changes and threshold breaches
- **Performance Monitoring**: Model drift detection and performance tracking
- **Modern Web Interface**: React dashboard with dark theme and real-time updates
- **RESTful API**: FastAPI backend with comprehensive endpoints
- **Docker Support**: Complete containerization for easy deployment

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   Database      │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   (PostgreSQL)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │              ┌─────────────────┐              │
         │              │   Redis Cache   │              │
         │              └─────────────────┘              │
         │                       │                       │
         │              ┌─────────────────┐              │
         │              │   ML Models     │              │
         │              └─────────────────┘              │
         │                       │                       │
         │              ┌─────────────────┐              │
         │              │   Data         │              │
         │              │   Connectors    │              │
         │              └─────────────────┘              │
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.8+
- Node.js 18+

### 1. Clone the Repository

```bash
git clone <repository-url>
cd credit-intelligence-platform
```

### 2. Start the Platform

```bash
# Start all services
docker-compose up -d

# Or start specific services
docker-compose up -d postgres redis
docker-compose up -d backend
docker-compose up -d frontend
```

### 3. Access the Platform

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Database**: localhost:5432

## Development Setup

### Backend Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start development server
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

## API Endpoints

### Authentication
All endpoints require Bearer token authentication.

### Core Endpoints

- `POST /api/v1/scores` - Generate credit score
- `GET /api/v1/scores/{entity_id}` - Get entity score
- `GET /api/v1/scores/{entity_id}/history` - Get score history
- `POST /api/v1/entities/search` - Search entities
- `GET /api/v1/alerts` - Get active alerts
- `POST /api/v1/alerts/configure` - Configure alerts
- `GET /api/v1/performance/metrics` - Get model performance

## Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/dbname

# Redis
REDIS_URL=redis://localhost:6379

# API Keys (for external services)
ALPHA_VANTAGE_API_KEY=your_key
YAHOO_FINANCE_API_KEY=your_key
```

### Alert Configuration

```json
{
  "entity_id": "company_1",
  "score_change_threshold": 0.1,
  "absolute_threshold": 0.3,
  "alert_levels": ["high", "critical"],
  "notification_channels": ["email"],
  "enabled": true
}
```

## Model Training

### Local Model Training

```bash
# Train XGBoost model
python scripts/train_xgboost_model.py

# Train Logistic Regression model
python scripts/train_logistic_model.py

# Evaluate ensemble model
python scripts/evaluate_ensemble.py
```

### Model Performance Monitoring

The platform includes automatic model performance tracking:

- Prediction accuracy monitoring
- Model drift detection
- Performance metrics export
- Automated retraining recommendations

## Testing

### Backend Tests

```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/unit/
pytest tests/integration/

# Run with coverage
pytest --cov=src tests/
```

### Frontend Tests

```bash
cd frontend
npm test
```

## Deployment

### Production Deployment

```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Deploy with production configuration
docker-compose -f docker-compose.prod.yml up -d
```

### Environment-Specific Configurations

- `docker-compose.yml` - Development environment
- `docker-compose.prod.yml` - Production environment
- `docker-compose.test.yml` - Testing environment

## Monitoring and Logging

### Health Checks

- Backend: `GET /health`
- Database connectivity
- Redis connectivity
- Model service status

### Logging

- Structured logging with JSON format
- Log levels: DEBUG, INFO, WARNING, ERROR
- Centralized log aggregation support

### Metrics

- API response times
- Model prediction latency
- Cache hit rates
- Database query performance

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:

- Create an issue in the repository
- Check the documentation in the `docs/` folder
- Review the API documentation at `/docs` endpoint

## Roadmap

- [ ] Advanced NLP for news sentiment analysis
- [ ] Real-time streaming data processing
- [ ] Multi-tenant architecture support
- [ ] Advanced visualization dashboards
- [ ] Mobile application
- [ ] Integration with external credit bureaus