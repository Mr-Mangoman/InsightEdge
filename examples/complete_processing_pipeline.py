"""
Complete Processing Pipeline Example for InsightEdge Credit Intelligence Platform.

This example demonstrates the full data processing pipeline:
1. Financial ratio calculation
2. Technical indicator analysis  
3. Feature normalization and selection
"""

import asyncio
import numpy as np
from datetime import datetime
from src.processing.financial_ratios import FinancialRatioCalculator, FinancialData
from src.processing.technical_indicators import TechnicalIndicatorEngine
from src.processing.feature_pipeline import (
    FeatureNormalizer, 
    PipelineConfig, 
    NormalizationMethod, 
    ImputationMethod,
    FeatureSelectionMethod
)


async def main():
    """Complete processing pipeline example."""
    
    print("🚀 InsightEdge Credit Intelligence - Complete Processing Pipeline")
    print("=" * 70)
    
    # Initialize all components
    ratio_calculator = FinancialRatioCalculator()
    
    try:
        indicator_engine = TechnicalIndicatorEngine()
    except ValueError as e:
        print(f"Warning: {e}")
        print("Set ALPHA_VANTAGE_API_KEY environment variable to use technical indicators")
        return
    
    # Configure feature pipeline
    pipeline_config = PipelineConfig(
        imputation_method=ImputationMethod.MEAN,
        normalization_method=NormalizationMethod.STANDARD,
        selection_method=FeatureSelectionMethod.CORRELATION,
        max_features=10,
        min_importance_threshold=0.05,
        outlier_detection_enabled=True
    )
    
    feature_normalizer = FeatureNormalizer(pipeline_config)
    
    # Step 1: Prepare financial data
    print("\n📊 Step 1: Financial Data Analysis")
    print("-" * 40)
    
    financial_data = FinancialData(
        # Balance Sheet
        total_assets=2500000,
        current_assets=800000,
        cash_and_equivalents=200000,
        accounts_receivable=300000,
        inventory=200000,
        total_liabilities=1500000,
        current_liabilities=400000,
        total_debt=800000,
        long_term_debt=600000,
        shareholders_equity=1000000,
        
        # Income Statement
        revenue=1800000,
        gross_profit=720000,
        operating_income=360000,
        net_income=200000,
        interest_expense=40000,
        
        # Market Data
        market_cap=2000000,
        share_price=40.0,
        shares_outstanding=50000,
        
        # Metadata
        period_end_date=datetime.now(),
        reporting_period="Q4"
    )
    
    # Calculate financial ratios
    financial_ratios = ratio_calculator.calculate_all_ratios(financial_data)
    
    print(f"Calculated {len(financial_ratios)} financial ratios:")
    for ratio_name, ratio_result in list(financial_ratios.items())[:5]:  # Show first 5
        print(f"  • {ratio_result.name}: {ratio_result.value:.3f}")
        print(f"    {ratio_result.interpretation}")
    
    if len(financial_ratios) > 5:
        print(f"  ... and {len(financial_ratios) - 5} more ratios")
    
    # Step 2: Technical indicator analysis
    print("\n📈 Step 2: Technical Indicator Analysis")
    print("-" * 40)
    
    try:
        # Fetch price data (using Apple as example)
        price_data = await indicator_engine.fetch_price_data("AAPL", period="daily", outputsize="compact")
        
        if len(price_data) >= 20:
            technical_indicators = indicator_engine.calculate_all_indicators(price_data)
            
            print(f"Calculated {len(technical_indicators)} technical indicators:")
            for indicator_name, indicator_result in list(technical_indicators.items())[:5]:  # Show first 5
                print(f"  • {indicator_result.name}: {indicator_result.value:.3f}")
                print(f"    {indicator_result.interpretation}")
                print(f"    Confidence: {indicator_result.confidence_score:.2f}")
            
            if len(technical_indicators) > 5:
                print(f"  ... and {len(technical_indicators) - 5} more indicators")
        else:
            print("Insufficient price data for technical analysis")
            technical_indicators = {}
            
    except Exception as e:
        print(f"Error fetching technical indicators: {e}")
        print("Using mock technical indicators for demonstration")
        
        # Create mock technical indicators for demonstration
        from src.processing.technical_indicators import IndicatorResult, IndicatorType
        technical_indicators = {
            'rsi_14': IndicatorResult(
                name="RSI (14-day)", value=65.5, indicator_type=IndicatorType.MOMENTUM,
                description="Mock RSI", interpretation="Bullish momentum",
                calculation_date=datetime.now(), lookback_period=14, confidence_score=0.85
            ),
            'volatility_20': IndicatorResult(
                name="Volatility (20-day)", value=0.28, indicator_type=IndicatorType.VOLATILITY,
                description="Mock Volatility", interpretation="Moderate volatility",
                calculation_date=datetime.now(), lookback_period=20, confidence_score=0.9
            ),
            'sma_20_deviation': IndicatorResult(
                name="SMA Deviation", value=0.03, indicator_type=IndicatorType.TREND,
                description="Mock SMA Deviation", interpretation="Price above trend",
                calculation_date=datetime.now(), lookback_period=20, confidence_score=0.8
            )
        }
    
    # Step 3: Feature normalization and selection
    print("\n🔧 Step 3: Feature Processing Pipeline")
    print("-" * 40)
    
    # Create mock target values for supervised feature selection
    # In practice, these would be historical credit scores or default indicators
    target_values = None  # Use unsupervised selection for this example
    
    # Fit and transform features
    if target_values:
        normalized_features, feature_metadata = feature_normalizer.fit_transform(
            financial_ratios, technical_indicators, target_values
        )
    else:
        normalized_features, feature_metadata = feature_normalizer.fit_transform(
            financial_ratios, technical_indicators
        )
    
    print(f"Processed {len(feature_metadata)} total features")
    print(f"Selected {len(normalized_features.columns)} features for ML model")
    print(f"Selection ratio: {len(normalized_features.columns) / len(feature_metadata):.2%}")
    
    # Step 4: Pipeline results and analysis
    print("\n📋 Step 4: Pipeline Results")
    print("-" * 40)
    
    # Get pipeline summary
    summary = feature_normalizer.get_pipeline_summary()
    
    print("Pipeline Configuration:")
    for key, value in summary['config'].items():
        print(f"  • {key}: {value}")
    
    print(f"\nQuality Metrics:")
    for key, value in summary['quality_metrics'].items():
        if value is not None:
            print(f"  • {key}: {value:.3f}")
    
    print(f"\nSelected Features:")
    for i, feature in enumerate(normalized_features.columns, 1):
        value = normalized_features[feature].iloc[0]
        print(f"  {i:2d}. {feature}: {value:.3f}")
    
    # Feature importance ranking
    importance_ranking = feature_normalizer.get_feature_importance_ranking()
    if importance_ranking:
        print(f"\nFeature Importance Ranking:")
        for i, (feature, score) in enumerate(importance_ranking[:5], 1):
            print(f"  {i:2d}. {feature}: {score:.3f}")
    
    # Step 5: Demonstrate transform on new data
    print("\n🔄 Step 5: Transform New Data")
    print("-" * 40)
    
    # Simulate new financial data (slightly different values)
    new_financial_data = FinancialData(
        total_assets=2600000,  # Slightly higher
        current_assets=850000,
        cash_and_equivalents=220000,
        accounts_receivable=320000,
        inventory=180000,
        total_liabilities=1550000,
        current_liabilities=420000,
        total_debt=750000,
        long_term_debt=580000,
        shareholders_equity=1050000,
        revenue=1900000,  # Higher revenue
        gross_profit=760000,
        operating_income=380000,
        net_income=220000,  # Higher profit
        interest_expense=35000,  # Lower interest
        market_cap=2200000,
        share_price=44.0,  # Higher price
        shares_outstanding=50000
    )
    
    # Calculate new ratios
    new_ratios = ratio_calculator.calculate_all_ratios(new_financial_data)
    
    # Transform using fitted pipeline
    new_normalized_features = feature_normalizer.transform(new_ratios, technical_indicators)
    
    print("New data transformed successfully!")
    print(f"Features shape: {new_normalized_features.shape}")
    
    # Compare with original
    print(f"\nFeature Comparison (Original vs New):")
    for feature in new_normalized_features.columns[:5]:  # Show first 5
        original_val = normalized_features[feature].iloc[0]
        new_val = new_normalized_features[feature].iloc[0]
        change = ((new_val - original_val) / original_val * 100) if original_val != 0 else 0
        print(f"  • {feature}:")
        print(f"    Original: {original_val:.3f}, New: {new_val:.3f}, Change: {change:+.1f}%")
    
    # Step 6: Credit risk assessment summary
    print("\n🎯 Step 6: Credit Risk Assessment Summary")
    print("-" * 40)
    
    # Analyze key financial health indicators
    key_ratios = ['current_ratio', 'debt_to_equity', 'return_on_equity', 'interest_coverage']
    
    print("Key Financial Health Indicators:")
    for ratio_name in key_ratios:
        if ratio_name in financial_ratios:
            ratio = financial_ratios[ratio_name]
            print(f"  • {ratio.name}: {ratio.value:.3f}")
            print(f"    Assessment: {ratio.interpretation}")
    
    # Overall risk assessment based on normalized features
    feature_values = normalized_features.values[0]
    risk_score = np.mean(feature_values)  # Simple average for demonstration
    
    print(f"\nOverall Risk Assessment:")
    print(f"  • Normalized Risk Score: {risk_score:.3f}")
    
    if risk_score > 0.6:
        risk_level = "Low Risk"
        color = "🟢"
    elif risk_score > 0.3:
        risk_level = "Moderate Risk"
        color = "🟡"
    else:
        risk_level = "High Risk"
        color = "🔴"
    
    print(f"  • Risk Level: {color} {risk_level}")
    
    print(f"\n✅ Processing pipeline completed successfully!")
    print(f"   Ready for ML model input with {len(normalized_features.columns)} features")


if __name__ == "__main__":
    asyncio.run(main())