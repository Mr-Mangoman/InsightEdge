"""
Example usage of the data processing components.

This example demonstrates how to use the FinancialRatioCalculator and 
TechnicalIndicatorEngine together for comprehensive credit analysis.
"""

import asyncio
from datetime import datetime
from src.processing.financial_ratios import FinancialRatioCalculator, FinancialData
from src.processing.technical_indicators import TechnicalIndicatorEngine


async def main():
    """Example of using both financial ratios and technical indicators."""
    
    # Initialize components
    ratio_calculator = FinancialRatioCalculator()
    
    # Note: You need to set ALPHA_VANTAGE_API_KEY environment variable
    try:
        indicator_engine = TechnicalIndicatorEngine()
    except ValueError as e:
        print(f"Warning: {e}")
        print("Set ALPHA_VANTAGE_API_KEY environment variable to use technical indicators")
        return
    
    # Example financial data (would typically come from SEC filings or financial APIs)
    financial_data = FinancialData(
        # Balance Sheet
        total_assets=1000000,
        current_assets=400000,
        cash_and_equivalents=100000,
        accounts_receivable=150000,
        inventory=100000,
        total_liabilities=600000,
        current_liabilities=200000,
        total_debt=300000,
        long_term_debt=250000,
        shareholders_equity=400000,
        
        # Income Statement
        revenue=800000,
        gross_profit=320000,
        operating_income=160000,
        net_income=80000,
        interest_expense=20000,
        
        # Market Data
        market_cap=1200000,
        share_price=50.0,
        shares_outstanding=24000,
        
        # Metadata
        period_end_date=datetime.now(),
        reporting_period="Q4"
    )
    
    # Calculate financial ratios
    print("=== Financial Ratio Analysis ===")
    ratios = ratio_calculator.calculate_all_ratios(financial_data)
    
    for ratio_name, ratio_result in ratios.items():
        print(f"{ratio_result.name}: {ratio_result.value:.3f}")
        print(f"  Category: {ratio_result.category.value}")
        print(f"  Interpretation: {ratio_result.interpretation}")
        print()
    
    # Fetch and analyze technical indicators
    print("=== Technical Indicator Analysis ===")
    try:
        # Fetch price data for a sample stock (e.g., Apple)
        price_data = await indicator_engine.fetch_price_data("AAPL", period="daily", outputsize="compact")
        
        if len(price_data) >= 20:
            indicators = indicator_engine.calculate_all_indicators(price_data)
            
            for indicator_name, indicator_result in indicators.items():
                print(f"{indicator_result.name}: {indicator_result.value:.3f}")
                print(f"  Type: {indicator_result.indicator_type.value}")
                print(f"  Interpretation: {indicator_result.interpretation}")
                print(f"  Confidence: {indicator_result.confidence_score:.2f}")
                print()
            
            # Normalize indicators for ML model input
            normalized_indicators = indicator_engine.normalize_indicators_for_scoring(indicators)
            print("=== Normalized Indicators (for ML model) ===")
            for name, value in normalized_indicators.items():
                print(f"{name}: {value:.3f}")
        else:
            print("Insufficient price data for technical analysis")
            
    except Exception as e:
        print(f"Error fetching technical indicators: {e}")
        print("This might be due to API rate limits or network issues")
    
    # Validate financial data
    print("\n=== Data Validation ===")
    is_valid, issues = ratio_calculator.validate_financial_data(financial_data)
    print(f"Data is valid: {is_valid}")
    if issues:
        print("Issues found:")
        for issue in issues:
            print(f"  - {issue}")


if __name__ == "__main__":
    asyncio.run(main())