from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List, Optional, Dict, Any
import logging
import json
from datetime import datetime, timedelta
from pydantic import BaseModel

# Import our services
from ..scoring.ensemble_model import EnsembleModel
from ..scoring.performance_monitor import ModelMonitor
from ..scoring.explainability_engine import ExplainabilityEngine
from ..scoring.alert_service import AlertService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Credit Intelligence Platform API",
    description="API for credit scoring and risk assessment",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Initialize services
ensemble_model = EnsembleModel()
model_monitor = ModelMonitor()
explainability_engine = ExplainabilityEngine()
alert_service = AlertService()

# Pydantic models
class CreditScoreRequest(BaseModel):
    entity_id: str
    features: Dict[str, float]

class CreditScoreResponse(BaseModel):
    entity_id: str
    score: float
    confidence: float
    model_version: str
    explanation: str
    timestamp: str

class EntitySearchRequest(BaseModel):
    query: str
    sector: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    limit: int = 50
    offset: int = 0

class AlertConfigRequest(BaseModel):
    entity_id: str
    score_change_threshold: float = 0.1
    absolute_threshold: float = 0.3
    alert_levels: List[str] = ["high", "critical"]
    notification_channels: List[str] = ["email"]
    enabled: bool = True

# Dependency for authentication
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # Simplified authentication - in production implement proper JWT validation
    if not credentials.credentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"user_id": "demo_user"}

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Credit Intelligence Platform API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "ensemble_model": "active",
            "model_monitor": "active",
            "explainability_engine": "active",
            "alert_service": "active"
        }
    }

@app.post("/api/v1/scores", response_model=CreditScoreResponse)
async def generate_credit_score(
    request: CreditScoreRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Generate credit score for an entity"""
    try:
        # Generate score using ensemble model
        score_result = ensemble_model.predict(request.features)
        
        # Generate explanation
        explanation = explainability_engine.generate_plain_language_explanation(
            shap_analysis={},  # Simplified - would include actual SHAP values
            entity_name=request.entity_id,
            score=score_result['score']
        )
        
        # Track prediction for monitoring
        model_monitor.track_prediction(
            entity_id=request.entity_id,
            actual_score=0.0,  # Would be actual score if available
            predicted_score=score_result['score'],
            confidence=score_result['confidence'],
            model_version=score_result['model_version'],
            features=request.features
        )
        
        # Check for alerts
        alert_service.detect_threshold_breach_alert(
            entity_id=request.entity_id,
            score=score_result['score'],
            timestamp=datetime.now()
        )
        
        return CreditScoreResponse(
            entity_id=request.entity_id,
            score=score_result['score'],
            confidence=score_result['confidence'],
            model_version=score_result['model_version'],
            explanation=explanation,
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error generating credit score: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/scores/{entity_id}")
async def get_credit_score(
    entity_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Get latest credit score for an entity"""
    try:
        # This would typically fetch from database
        # For demo purposes, return mock data
        return {
            "entity_id": entity_id,
            "score": 0.75,
            "confidence": 0.85,
            "model_version": "v1.0",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error fetching credit score: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/scores/{entity_id}/history")
async def get_score_history(
    entity_id: str,
    days: int = Query(30, description="Number of days of history"),
    current_user: Dict = Depends(get_current_user)
):
    """Get credit score history for an entity"""
    try:
        # Mock historical data
        history = []
        base_date = datetime.now() - timedelta(days=days)
        
        for i in range(days):
            date = base_date + timedelta(days=i)
            history.append({
                "date": date.isoformat(),
                "score": 0.7 + (i * 0.001) + (0.02 * (i % 7)),  # Mock trend
                "confidence": 0.8 + (0.1 * (i % 3))
            })
            
        return {
            "entity_id": entity_id,
            "history": history,
            "period_days": days
        }
        
    except Exception as e:
        logger.error(f"Error fetching score history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/entities/search")
async def search_entities(
    request: EntitySearchRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Search entities with filtering"""
    try:
        # Mock search results
        results = [
            {
                "entity_id": f"company_{i}",
                "name": f"Company {i}",
                "sector": "Technology" if i % 2 == 0 else "Finance",
                "current_score": 0.7 + (i * 0.05),
                "last_updated": datetime.now().isoformat()
            }
            for i in range(1, min(request.limit + 1, 11))
        ]
        
        # Apply filters
        if request.sector:
            results = [r for r in results if r["sector"].lower() == request.sector.lower()]
            
        return {
            "results": results,
            "total": len(results),
            "limit": request.limit,
            "offset": request.offset
        }
        
    except Exception as e:
        logger.error(f"Error searching entities: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/alerts")
async def get_alerts(
    entity_id: Optional[str] = None,
    level: Optional[str] = None,
    current_user: Dict = Depends(get_current_user)
):
    """Get active alerts"""
    try:
        alerts = alert_service.get_active_alerts(
            entity_id=entity_id,
            alert_level=level
        )
        
        return {
            "alerts": alerts,
            "total": len(alerts)
        }
        
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/alerts/configure")
async def configure_alerts(
    request: AlertConfigRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Configure alert settings for an entity"""
    try:
        success = alert_service.configure_alerts(
            entity_id=request.entity_id,
            config=request.dict()
        )
        
        if success:
            return {"message": "Alert configuration updated successfully"}
        else:
            raise HTTPException(status_code=400, detail="Failed to update alert configuration")
            
    except Exception as e:
        logger.error(f"Error configuring alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Acknowledge an alert"""
    try:
        success = alert_service.acknowledge_alert(
            alert_id=alert_id,
            user_id=current_user["user_id"]
        )
        
        if success:
            return {"message": "Alert acknowledged successfully"}
        else:
            raise HTTPException(status_code=404, detail="Alert not found")
            
    except Exception as e:
        logger.error(f"Error acknowledging alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/performance/metrics")
async def get_performance_metrics(
    days: int = Query(30, description="Number of days for metrics"),
    current_user: Dict = Depends(get_current_user)
):
    """Get model performance metrics"""
    try:
        metrics = model_monitor.calculate_performance_metrics(days=days)
        drift_indicators = model_monitor.get_model_drift_indicators()
        
        return {
            "performance_metrics": metrics,
            "drift_indicators": drift_indicators,
            "period_days": days
        }
        
    except Exception as e:
        logger.error(f"Error fetching performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
