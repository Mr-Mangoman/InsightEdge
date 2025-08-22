"""
Ensemble Model Demo for InsightEdge Credit Intelligence Platform.

This example demonstrates the ensemble model functionality combining
Kaggle API and local backup models with performance monitoring.
"""

import asyncio
import json
import sys
import os
from datetime import datetime
from typing import Dict, Any

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.scoring.ensemble_model import (
    EnsembleModelService, EnsembleConfig, ModelType
)
from src.scoring.kaggle_service import KaggleModelConfig
from src.scoring.local_model import LocalModelConfig
from src.scoring.performance_monitor import PerformanceMonitor


async def demo_ensemble_predictions():
    """Demonstrate ensemble model predictions."""
    print("=== InsightEdge Ensemble Model Demo ===\n")
    
    # Configuration
    kaggle_config = KaggleModelConfig(
        username="demo_user",
        api_key="demo_key",
        dataset_name="credit_scoring_model",
        model_version="1.0"
    )
    
    local_config = LocalModelConfig(
        model_path="models/demo_local_model.pkl",
        scaler_path="models/demo_scaler.pkl",
        feature_importance_path="models/demo_importance.json"
    )
    
    ensemble_config = EnsembleConfig(
        primary_weight=0.7,
        backup_weight=0.3,
        fallback_timeout=3.0,
        enable_concurrent_prediction=True,
        max_concurrent_workers=3
    )
    
    # Sample company features
    sample_companies = {
        "AAPL": {
            'current_ratio': 1.8,
            'debt_to_equity': 0.3,
            'return_on_equity': 0.25,
            'return_on_assets': 0.15,
            'interest_coverage': 8.0,
            'asset_turnover': 1.1,
            'gross_margin': 0.4,
            'operating_margin': 0.25,
            'rsi_14': 45.0,
            'volatility_20': 0.2,
            'price_momentum': 0.08,
            'pe_ratio': 18.0,
            'pb_ratio': 3.5,
            'market_cap': 2500000000000,
            'leadership_risk': 0.0,
            'financial_event_impact': 0.05,
            'operational_risk': 0.0,
            'regulatory_risk': 0.0,
            'company_age': 45.0,
            'industry_risk': 0.5,
            'company_size': 2.0
        },
        "TSLA": {
            'current_ratio': 1.2,
            'debt_to_equity': 0.8,
            'return_on_equity': 0.18,
            'return_on_assets': 0.08,
            'interest_coverage': 3.5,
            'asset_turnover': 0.9,
            'gross_margin': 0.22,
            'operating_margin': 0.08,
            'rsi_14': 65.0,
            'volatility_20': 0.45,
            'price_momentum': 0.15,
            'pe_ratio': 35.0,
            'pb_ratio': 8.0,
            'market_cap': 800000000000,
            'leadership_risk': 0.1,
            'financial_event_impact': 0.0,
            'operational_risk': 0.05,
            'regulatory_risk': 0.1,
            'company_age': 20.0,
            'industry_risk': 1.5,
            'company_size': 2.0
        },
        "STARTUP_CO": {
            'current_ratio': 0.8,
            'debt_to_equity': 2.5,
            'return_on_equity': -0.05,
            'return_on_assets': -0.02,
            'interest_coverage': 1.2,
            'asset_turnover': 1.5,
            'gross_margin': 0.15,
            'operating_margin': -0.1,
            'rsi_14': 30.0,
            'volatility_20': 0.8,
            'price_momentum': -0.2,
            'pe_ratio': -1.0,  # Negative earnings
            'pb_ratio': 1.5,
            'market_cap': 50000000,
            'leadership_risk': 0.3,
            'financial_event_impact': 0.2,
            'operational_risk': 0.4,
            'regulatory_risk': 0.1,
            'company_age': 3.0,
            'industry_risk': 2.0,
            'company_size': 0.0
        }
    }
    
    # Initialize performance monitor
    performance_monitor = PerformanceMonitor("demo_performance_data")
    
    # Initialize ensemble service
    async with EnsembleModelService(
        kaggle_config=kaggle_config,
        local_config=local_config,
        ensemble_config=ensemble_config
    ) as ensemble_service:
        
        print("1. Individual Company Predictions")
        print("-" * 50)
        
        # Make predictions for each company
        predictions = {}
        for company_id, features in sample_companies.items():
            print(f"\nPredicting for {company_id}...")
            
            try:
                prediction = await ensemble_service.predict_with_ensemble(
                    entity_id=company_id,
                    features=features
                )
                
                predictions[company_id] = prediction
                
                # Record performance metrics
                performance_monitor.record_prediction_performance(
                    entity_id=company_id,
                    kaggle_available=prediction.kaggle_response is not None,
                    local_available=prediction.local_response is not None,
                    kaggle_score=prediction.kaggle_response.credit_score if prediction.kaggle_response else None,
                    local_score=prediction.local_response.credit_score if prediction.local_response else None,
                    ensemble_score=prediction.credit_score,
                    model_agreement=prediction.model_agreement_score,
                    kaggle_response_time=prediction.kaggle_response.processing_time_ms if prediction.kaggle_response else None,
                    local_response_time=float(prediction.processing_time_ms)
                )
                
                # Display results
                print(f"  Credit Score: {prediction.credit_score}")
                print(f"  Risk Level: {prediction.risk_level}")
                print(f"  Confidence: {prediction.confidence:.2%}")
                print(f"  Primary Model: {prediction.primary_model_used}")
                print(f"  Model Agreement: {prediction.model_agreement_score:.2%}")
                print(f"  Processing Time: {prediction.processing_time_ms}ms")
                
                # Show top feature contributions
                if prediction.feature_contributions:
                    print("  Top Contributing Factors:")
                    for contrib in prediction.feature_contributions[:3]:
                        feature = contrib.get('feature', 'Unknown')
                        impact = contrib.get('ensemble_contribution', 0)
                        print(f"    - {feature}: {impact:+.3f}")
                
            except Exception as e:
                print(f"  Error: {e}")
        
        print("\n\n2. Batch Prediction Demo")
        print("-" * 50)
        
        # Prepare batch requests
        batch_requests = [
            {'entity_id': company_id, 'features': features}
            for company_id, features in sample_companies.items()
        ]
        
        print(f"Processing {len(batch_requests)} companies in batch...")
        
        batch_results = await ensemble_service.batch_predict(batch_requests)
        
        print(f"Successfully processed {len(batch_results)} predictions")
        for result in batch_results:
            print(f"  {result.entity_id}: {result.credit_score} ({result.risk_level})")
        
        print("\n\n3. Performance Analysis")
        print("-" * 50)
        
        # Get model status
        model_status = ensemble_service.get_model_status()
        print("Model Status:")
        print(f"  Local Model Trained: {model_status['local_model']['is_trained']}")
        print(f"  Local Model Features: {model_status['local_model']['feature_count']}")
        print(f"  Kaggle Service Available: {model_status['kaggle_service']['is_available']}")
        print(f"  Performance History: {model_status['performance_history_count']} records")
        
        # Generate performance comparison
        comparison = ensemble_service.get_performance_comparison()
        print(f"\nPerformance Comparison (Report ID: {comparison.comparison_id}):")
        print(f"  Kaggle Metrics: {comparison.kaggle_metrics}")
        print(f"  Local Metrics: {comparison.local_metrics}")
        print(f"  Model Agreement Rate: {comparison.agreement_rate:.2%}")
        print(f"  Average Score Difference: {comparison.average_score_difference:.1f}")
        print(f"  Recommendation: {comparison.recommendation}")
        
        # Get real-time metrics from performance monitor
        real_time_metrics = performance_monitor.get_real_time_metrics()
        if real_time_metrics['status'] == 'active':
            print(f"\nReal-time Metrics:")
            metrics = real_time_metrics['metrics']
            print(f"  Kaggle Availability: {metrics['kaggle_availability_rate']:.2%}")
            print(f"  Local Availability: {metrics['local_availability_rate']:.2%}")
            print(f"  Total Predictions (last hour): {metrics['total_predictions_last_hour']}")
        
        print("\n\n4. Model Comparison Analysis")
        print("-" * 50)
        
        # Compare predictions across models
        if len(predictions) >= 2:
            print("Credit Score Comparison:")
            print(f"{'Company':<12} {'Score':<6} {'Risk Level':<10} {'Primary Model':<15} {'Agreement':<10}")
            print("-" * 65)
            
            for company_id, prediction in predictions.items():
                print(f"{company_id:<12} {prediction.credit_score:<6} {prediction.risk_level:<10} "
                      f"{prediction.primary_model_used:<15} {prediction.model_agreement_score:.2%}")
        
        print("\n\n5. Feature Importance Analysis")
        print("-" * 50)
        
        # Analyze feature importance across predictions
        all_features = {}
        for company_id, prediction in predictions.items():
            for contrib in prediction.feature_contributions:
                feature = contrib.get('feature', 'Unknown')
                importance = abs(contrib.get('ensemble_contribution', 0))
                
                if feature not in all_features:
                    all_features[feature] = []
                all_features[feature].append(importance)
        
        # Calculate average importance
        avg_importance = {}
        for feature, importances in all_features.items():
            avg_importance[feature] = sum(importances) / len(importances)
        
        # Sort by importance
        sorted_features = sorted(avg_importance.items(), key=lambda x: x[1], reverse=True)
        
        print("Average Feature Importance Across All Predictions:")
        for i, (feature, importance) in enumerate(sorted_features[:10]):
            print(f"  {i+1:2d}. {feature:<25} {importance:.4f}")
        
        print("\n\n6. Risk Level Distribution")
        print("-" * 50)
        
        risk_distribution = {}
        for prediction in predictions.values():
            risk_level = prediction.risk_level
            risk_distribution[risk_level] = risk_distribution.get(risk_level, 0) + 1
        
        print("Risk Level Distribution:")
        for risk_level, count in sorted(risk_distribution.items()):
            percentage = (count / len(predictions)) * 100
            print(f"  {risk_level:<12} {count} companies ({percentage:.1f}%)")
        
        # Generate and save performance report
        print("\n\n7. Performance Report Generation")
        print("-" * 50)
        
        detailed_report = performance_monitor.generate_comparison_report(hours_back=1)
        report_path = performance_monitor.export_report_to_json(detailed_report)
        print(f"Detailed performance report saved to: {report_path}")
        
        print("\nDemo completed successfully!")


def display_prediction_details(prediction, company_id: str):
    """Display detailed prediction information."""
    print(f"\n=== {company_id} Credit Analysis ===")
    print(f"Credit Score: {prediction.credit_score}/100")
    print(f"Risk Level: {prediction.risk_level}")
    print(f"Confidence: {prediction.confidence:.1%}")
    print(f"Model Used: {prediction.primary_model_used}")
    
    if prediction.backup_model_used:
        print("⚠️  Backup model was used")
    
    print(f"Model Agreement: {prediction.model_agreement_score:.1%}")
    print(f"Processing Time: {prediction.processing_time_ms}ms")
    
    if prediction.feature_contributions:
        print("\nTop Risk Factors:")
        for i, contrib in enumerate(prediction.feature_contributions[:5], 1):
            feature = contrib.get('feature', 'Unknown')
            impact = contrib.get('ensemble_contribution', 0)
            direction = "↑" if impact > 0 else "↓"
            print(f"  {i}. {feature}: {direction} {abs(impact):.3f}")


if __name__ == "__main__":
    # Run the demo
    asyncio.run(demo_ensemble_predictions())