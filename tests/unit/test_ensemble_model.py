"""
Unit tests for ensemble model service.

Tests ensemble predictions, fallback logic, and performance comparison utilities.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta
from typing import Dict, Any

from src.scoring.ensemble_model import (
    EnsembleModelService, EnsembleConfig, ModelType, EnsemblePredictionResponse,
    ModelPerformanceComparison
)
from src.scoring.kaggle_service import (
    KaggleModelService, PredictionResponse, KaggleModelConfig
)
from src.scoring.local_model import (
    LocalCreditModel, LocalPredictionResponse, LocalModelConfig
)


@pytest.fixture
def sample_features():
    """Sample feature set for testing."""
    return {
        'current_ratio': 1.5,
        'debt_to_equity': 0.5,
        'return_on_equity': 0.12,
        'return_on_assets': 0.06,
        'interest_coverage': 5.0,
        'asset_turnover': 1.2,
        'gross_margin': 0.3,
        'operating_margin': 0.15,
        'rsi_14': 55.0,
        'volatility_20': 0.25,
        'price_momentum': 0.05,
        'pe_ratio': 15.0,
        'pb_ratio': 2.0,
        'market_cap': 1000000000,
        'leadership_risk': 0.0,
        'financial_event_impact': 0.1,
        'operational_risk': 0.0,
        'regulatory_risk': 0.0,
        'company_age': 10.0,
        'industry_risk': 1.0,
        'company_size': 1.0
    }


@pytest.fixture
def kaggle_config():
    """Kaggle configuration for testing."""
    return KaggleModelConfig(
        username="test_user",
        api_key="test_key",
        dataset_name="test_dataset",
        model_version="1.0"
    )


@pytest.fixture
def local_config():
    """Local model configuration for testing."""
    return LocalModelConfig(
        model_path="test_models/local_model.pkl",
        scaler_path="test_models/scaler.pkl",
        feature_importance_path="test_models/importance.json"
    )


@pytest.fixture
def ensemble_config():
    """Ensemble configuration for testing."""
    return EnsembleConfig(
        primary_weight=0.7,
        backup_weight=0.3,
        fallback_timeout=2.0,
        enable_concurrent_prediction=True,
        max_concurrent_workers=2
    )


@pytest.fixture
def mock_kaggle_response():
    """Mock Kaggle API response."""
    return PredictionResponse(
        entity_id="TEST001",
        credit_score=75,
        probability=0.75,
        risk_level="Low",
        confidence=0.85,
        shap_explanations=[
            {
                'feature': 'return_on_equity',
                'value': 0.12,
                'shap_value': 0.15,
                'contribution': 'positive',
                'description': 'Strong profitability'
            },
            {
                'feature': 'current_ratio',
                'value': 1.5,
                'shap_value': 0.08,
                'contribution': 'positive',
                'description': 'Good liquidity'
            }
        ],
        model_version="1.0",
        prediction_timestamp=datetime.now(),
        processing_time_ms=150
    )


@pytest.fixture
def mock_local_response():
    """Mock local model response."""
    return LocalPredictionResponse(
        entity_id="TEST001",
        credit_score=72,
        probability=0.72,
        risk_level="Low",
        confidence=0.78,
        feature_contributions=[
            {
                'feature': 'return_on_equity',
                'value': 0.12,
                'contribution': 0.14,
                'importance': 0.9,
                'impact': 'positive'
            },
            {
                'feature': 'debt_to_equity',
                'value': 0.5,
                'contribution': 0.06,
                'importance': 0.7,
                'impact': 'positive'
            }
        ],
        prediction_timestamp=datetime.now()
    )


class TestEnsembleModelService:
    """Test cases for EnsembleModelService."""
    
    @pytest.mark.asyncio
    async def test_ensemble_initialization(self, kaggle_config, local_config, ensemble_config):
        """Test ensemble service initialization."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local:
            mock_local_instance = Mock()
            mock_local_instance.is_trained = True
            mock_local.return_value = mock_local_instance
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            assert service.kaggle_config == kaggle_config
            assert service.local_config == local_config
            assert service.ensemble_config == ensemble_config
            assert service.local_model == mock_local_instance
            assert len(service.performance_history) == 0
    
    @pytest.mark.asyncio
    async def test_successful_ensemble_prediction(self, kaggle_config, local_config, 
                                                ensemble_config, sample_features,
                                                mock_kaggle_response, mock_local_response):
        """Test successful prediction using both models."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            # Setup local model mock
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local.predict.return_value = mock_local_response
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Mock Kaggle service
            mock_kaggle_service = AsyncMock()
            mock_kaggle_service.predict_credit_score.return_value = mock_kaggle_response
            service.kaggle_service = mock_kaggle_service
            
            # Make prediction
            result = await service.predict_with_ensemble(
                entity_id="TEST001",
                features=sample_features
            )
            
            # Verify ensemble response
            assert isinstance(result, EnsemblePredictionResponse)
            assert result.entity_id == "TEST001"
            assert result.primary_model_used == ModelType.ENSEMBLE.value
            assert not result.backup_model_used
            assert result.kaggle_response == mock_kaggle_response
            assert result.local_response == mock_local_response
            
            # Verify ensemble score is weighted combination
            expected_score = int(75 * 0.7 + 72 * 0.3)  # Weighted average
            assert abs(result.credit_score - expected_score) <= 1
            
            # Verify model agreement calculation
            score_diff = abs(75 - 72)
            expected_agreement = max(0, 1 - (score_diff / 100))
            assert abs(result.model_agreement_score - expected_agreement) < 0.01
    
    @pytest.mark.asyncio
    async def test_kaggle_only_prediction(self, kaggle_config, local_config, 
                                        ensemble_config, sample_features,
                                        mock_kaggle_response):
        """Test prediction when only Kaggle model succeeds."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            # Setup local model to fail
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local.predict.side_effect = Exception("Local model failed")
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Mock Kaggle service
            mock_kaggle_service = AsyncMock()
            mock_kaggle_service.predict_credit_score.return_value = mock_kaggle_response
            service.kaggle_service = mock_kaggle_service
            
            # Make prediction
            result = await service.predict_with_ensemble(
                entity_id="TEST001",
                features=sample_features
            )
            
            # Verify Kaggle-only response
            assert result.entity_id == "TEST001"
            assert result.primary_model_used == ModelType.KAGGLE_PRIMARY.value
            assert not result.backup_model_used
            assert result.credit_score == mock_kaggle_response.credit_score
            assert result.kaggle_response == mock_kaggle_response
            assert result.local_response is None
            assert result.model_agreement_score == 1.0  # Perfect agreement with self
    
    @pytest.mark.asyncio
    async def test_local_fallback_prediction(self, kaggle_config, local_config, 
                                           ensemble_config, sample_features,
                                           mock_local_response):
        """Test fallback to local model when Kaggle fails."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            # Setup local model
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local.predict.return_value = mock_local_response
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Mock Kaggle service to fail
            mock_kaggle_service = AsyncMock()
            mock_kaggle_service.predict_credit_score.side_effect = Exception("Kaggle API failed")
            service.kaggle_service = mock_kaggle_service
            
            # Make prediction
            result = await service.predict_with_ensemble(
                entity_id="TEST001",
                features=sample_features
            )
            
            # Verify local fallback response
            assert result.entity_id == "TEST001"
            assert result.primary_model_used == ModelType.LOCAL_BACKUP.value
            assert result.backup_model_used
            assert result.credit_score == mock_local_response.credit_score
            assert result.kaggle_response is None
            assert result.local_response == mock_local_response
            assert result.model_agreement_score == 1.0  # Perfect agreement with self
    
    @pytest.mark.asyncio
    async def test_both_models_fail(self, kaggle_config, local_config, 
                                  ensemble_config, sample_features):
        """Test default prediction when both models fail."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            # Setup local model to fail
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local.predict.side_effect = Exception("Local model failed")
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Mock Kaggle service to fail
            mock_kaggle_service = AsyncMock()
            mock_kaggle_service.predict_credit_score.side_effect = Exception("Kaggle API failed")
            service.kaggle_service = mock_kaggle_service
            
            # Make prediction
            result = await service.predict_with_ensemble(
                entity_id="TEST001",
                features=sample_features
            )
            
            # Verify default response
            assert result.entity_id == "TEST001"
            assert result.primary_model_used == "default"
            assert result.backup_model_used
            assert result.credit_score == 50  # Default neutral score
            assert result.confidence <= 0.1  # Very low confidence
            assert result.kaggle_response is None
            assert result.local_response is None
    
    @pytest.mark.asyncio
    async def test_concurrent_vs_sequential_prediction(self, kaggle_config, local_config, 
                                                     sample_features, mock_kaggle_response, 
                                                     mock_local_response):
        """Test both concurrent and sequential prediction modes."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local.predict.return_value = mock_local_response
            mock_local_class.return_value = mock_local
            
            # Test concurrent mode
            concurrent_config = EnsembleConfig(enable_concurrent_prediction=True)
            concurrent_service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=concurrent_config
            )
            
            mock_kaggle_service = AsyncMock()
            mock_kaggle_service.predict_credit_score.return_value = mock_kaggle_response
            concurrent_service.kaggle_service = mock_kaggle_service
            
            concurrent_result = await concurrent_service.predict_with_ensemble(
                entity_id="TEST001",
                features=sample_features
            )
            
            # Test sequential mode
            sequential_config = EnsembleConfig(enable_concurrent_prediction=False)
            sequential_service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=sequential_config
            )
            
            sequential_service.kaggle_service = mock_kaggle_service
            sequential_service.local_model = mock_local
            
            sequential_result = await sequential_service.predict_with_ensemble(
                entity_id="TEST001",
                features=sample_features
            )
            
            # Both should produce similar results
            assert concurrent_result.credit_score == sequential_result.credit_score
            assert concurrent_result.primary_model_used == sequential_result.primary_model_used
    
    @pytest.mark.asyncio
    async def test_batch_prediction(self, kaggle_config, local_config, ensemble_config,
                                  sample_features, mock_kaggle_response, mock_local_response):
        """Test batch prediction functionality."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local.predict.return_value = mock_local_response
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            mock_kaggle_service = AsyncMock()
            mock_kaggle_service.predict_credit_score.return_value = mock_kaggle_response
            service.kaggle_service = mock_kaggle_service
            
            # Prepare batch requests
            batch_requests = [
                {'entity_id': 'TEST001', 'features': sample_features},
                {'entity_id': 'TEST002', 'features': sample_features},
                {'entity_id': 'TEST003', 'features': sample_features}
            ]
            
            # Process batch
            results = await service.batch_predict(batch_requests)
            
            # Verify results
            assert len(results) == 3
            for i, result in enumerate(results):
                assert isinstance(result, EnsemblePredictionResponse)
                assert result.entity_id == f'TEST00{i+1}'
    
    def test_performance_comparison_with_data(self, kaggle_config, local_config, ensemble_config):
        """Test performance comparison with historical data."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Add mock performance history
            service.performance_history = [
                {
                    'timestamp': datetime.now() - timedelta(minutes=30),
                    'entity_id': 'TEST001',
                    'kaggle_available': True,
                    'local_available': True,
                    'kaggle_score': 75,
                    'local_score': 72,
                    'ensemble_score': 74,
                    'model_agreement': 0.97,
                    'ensemble_confidence': 0.85,
                    'processing_time_ms': 150
                },
                {
                    'timestamp': datetime.now() - timedelta(minutes=20),
                    'entity_id': 'TEST002',
                    'kaggle_available': True,
                    'local_available': True,
                    'kaggle_score': 68,
                    'local_score': 70,
                    'ensemble_score': 69,
                    'model_agreement': 0.98,
                    'ensemble_confidence': 0.82,
                    'processing_time_ms': 180
                },
                {
                    'timestamp': datetime.now() - timedelta(minutes=10),
                    'entity_id': 'TEST003',
                    'kaggle_available': False,
                    'local_available': True,
                    'kaggle_score': None,
                    'local_score': 65,
                    'ensemble_score': 65,
                    'model_agreement': 1.0,
                    'ensemble_confidence': 0.78,
                    'processing_time_ms': 50
                }
            ]
            
            # Get performance comparison
            comparison = service.get_performance_comparison()
            
            # Verify comparison results
            assert isinstance(comparison, ModelPerformanceComparison)
            assert comparison.kaggle_metrics['availability_rate'] == 2/3  # 2 out of 3 available
            assert comparison.local_metrics['availability_rate'] == 1.0  # All available
            assert comparison.agreement_rate > 0.9  # High agreement
            assert comparison.average_score_difference < 5  # Low score difference
            # The recommendation should mention Kaggle reliability since it's 66% (below 80% threshold)
            assert "kaggle" in comparison.recommendation.lower() and "reliability" in comparison.recommendation.lower()
    
    def test_performance_comparison_no_data(self, kaggle_config, local_config, ensemble_config):
        """Test performance comparison with no historical data."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Get performance comparison with no data
            comparison = service.get_performance_comparison()
            
            # Verify empty comparison
            assert isinstance(comparison, ModelPerformanceComparison)
            assert comparison.kaggle_metrics == {}
            assert comparison.local_metrics == {}
            assert comparison.agreement_rate == 0.0
            assert comparison.average_score_difference == 0.0
            assert "insufficient data" in comparison.recommendation.lower()
    
    def test_model_status(self, kaggle_config, local_config, ensemble_config):
        """Test model status reporting."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local.training_date = datetime.now()
            mock_local.needs_retraining.return_value = False
            mock_local.feature_names = ['feature1', 'feature2', 'feature3']
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Get model status
            status = service.get_model_status()
            
            # Verify status information
            assert 'ensemble_config' in status
            assert 'local_model' in status
            assert 'kaggle_service' in status
            assert status['local_model']['is_trained']
            assert status['local_model']['feature_count'] == 3
            assert not status['local_model']['needs_retraining']
    
    def test_feature_contribution_merging(self, kaggle_config, local_config, ensemble_config):
        """Test merging of feature contributions from both models."""
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Mock explanations from both models
            kaggle_explanations = [
                {'feature': 'return_on_equity', 'shap_value': 0.15, 'value': 0.12, 'description': 'ROE impact'},
                {'feature': 'current_ratio', 'shap_value': 0.08, 'value': 1.5, 'description': 'Liquidity impact'}
            ]
            
            local_contributions = [
                {'feature': 'return_on_equity', 'contribution': 0.14, 'value': 0.12},
                {'feature': 'debt_to_equity', 'contribution': 0.06, 'value': 0.5}
            ]
            
            # Merge contributions
            merged = service._merge_feature_contributions(
                kaggle_explanations, local_contributions, 0.7, 0.3
            )
            
            # Verify merged results
            assert len(merged) >= 2
            
            # Check return_on_equity (appears in both)
            roe_contrib = next((c for c in merged if c['feature'] == 'return_on_equity'), None)
            assert roe_contrib is not None
            assert roe_contrib['kaggle_contribution'] == 0.15
            assert roe_contrib['local_contribution'] == 0.14
            
            # Check debt_to_equity (local only)
            debt_contrib = next((c for c in merged if c['feature'] == 'debt_to_equity'), None)
            assert debt_contrib is not None
            assert debt_contrib['kaggle_contribution'] == 0
            assert debt_contrib['local_contribution'] == 0.06
    
    @pytest.mark.asyncio
    async def test_timeout_handling(self, kaggle_config, local_config, sample_features):
        """Test timeout handling for Kaggle API calls."""
        # Set very short timeout
        ensemble_config = EnsembleConfig(fallback_timeout=0.001)  # 1ms timeout
        
        with patch('src.scoring.ensemble_model.LocalCreditModel') as mock_local_class:
            mock_local = Mock()
            mock_local.is_trained = True
            mock_local.predict.return_value = LocalPredictionResponse(
                entity_id="TEST001",
                credit_score=70,
                probability=0.7,
                risk_level="Low",
                confidence=0.8,
                feature_contributions=[],
                prediction_timestamp=datetime.now()
            )
            mock_local_class.return_value = mock_local
            
            service = EnsembleModelService(
                kaggle_config=kaggle_config,
                local_config=local_config,
                ensemble_config=ensemble_config
            )
            
            # Mock slow Kaggle service
            mock_kaggle_service = AsyncMock()
            async def slow_predict(*args, **kwargs):
                await asyncio.sleep(1)  # Longer than timeout
                return Mock()
            
            mock_kaggle_service.predict_credit_score = slow_predict
            service.kaggle_service = mock_kaggle_service
            
            # Make prediction
            result = await service.predict_with_ensemble(
                entity_id="TEST001",
                features=sample_features
            )
            
            # Should fallback to local model due to timeout
            assert result.primary_model_used == ModelType.LOCAL_BACKUP.value
            assert result.backup_model_used
            assert result.kaggle_response is None
            assert result.local_response is not None


if __name__ == "__main__":
    pytest.main([__file__])