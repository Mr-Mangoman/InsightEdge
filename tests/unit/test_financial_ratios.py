"""
Unit tests for Financial Ratio Calculator.

Tests all ratio calculations, trend analysis, and data validation functionality.
"""

import pytest
from datetime import datetime, timedelta
from src.processing.financial_ratios import (
    FinancialRatioCalculator, 
    FinancialData, 
    RatioResult, 
    RatioCategory
)


class TestFinancialRatioCalculator:
    """Test suite for FinancialRatioCalculator class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.calculator = FinancialRatioCalculator()
        
        # Sample financial data for testing
        self.sample_data = FinancialData(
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
    
    def test_current_ratio_calculation(self):
        """Test current ratio calculation."""
        ratios = self.calculator._calculate_liquidity_ratios(self.sample_data)
        
        assert 'current_ratio' in ratios
        current_ratio = ratios['current_ratio']
        
        assert current_ratio.value == 2.0  # 400000 / 200000
        assert current_ratio.category == RatioCategory.LIQUIDITY
        assert current_ratio.name == "Current Ratio"
        assert "Strong liquidity position" in current_ratio.interpretation
    
    def test_quick_ratio_calculation(self):
        """Test quick ratio calculation."""
        ratios = self.calculator._calculate_liquidity_ratios(self.sample_data)
        
        assert 'quick_ratio' in ratios
        quick_ratio = ratios['quick_ratio']
        
        # (400000 - 100000) / 200000 = 1.5
        assert quick_ratio.value == 1.5
        assert quick_ratio.category == RatioCategory.LIQUIDITY
        assert "Excellent short-term liquidity" in quick_ratio.interpretation
    
    def test_cash_ratio_calculation(self):
        """Test cash ratio calculation."""
        ratios = self.calculator._calculate_liquidity_ratios(self.sample_data)
        
        assert 'cash_ratio' in ratios
        cash_ratio = ratios['cash_ratio']
        
        assert cash_ratio.value == 0.5  # 100000 / 200000
        assert "Strong cash position" in cash_ratio.interpretation
    
    def test_debt_to_equity_calculation(self):
        """Test debt-to-equity ratio calculation."""
        ratios = self.calculator._calculate_leverage_ratios(self.sample_data)
        
        assert 'debt_to_equity' in ratios
        debt_to_equity = ratios['debt_to_equity']
        
        assert debt_to_equity.value == 0.75  # 300000 / 400000
        assert debt_to_equity.category == RatioCategory.LEVERAGE
        assert "High leverage" in debt_to_equity.interpretation
    
    def test_debt_ratio_calculation(self):
        """Test debt ratio calculation."""
        ratios = self.calculator._calculate_leverage_ratios(self.sample_data)
        
        assert 'debt_ratio' in ratios
        debt_ratio = ratios['debt_ratio']
        
        assert debt_ratio.value == 0.3  # 300000 / 1000000
        assert "Low financial risk" in debt_ratio.interpretation
    
    def test_interest_coverage_calculation(self):
        """Test interest coverage ratio calculation."""
        ratios = self.calculator._calculate_leverage_ratios(self.sample_data)
        
        assert 'interest_coverage' in ratios
        interest_coverage = ratios['interest_coverage']
        
        assert interest_coverage.value == 8.0  # 160000 / 20000
        assert "Strong ability to service debt" in interest_coverage.interpretation
    
    def test_return_on_equity_calculation(self):
        """Test ROE calculation."""
        ratios = self.calculator._calculate_profitability_ratios(self.sample_data)
        
        assert 'return_on_equity' in ratios
        roe = ratios['return_on_equity']
        
        assert roe.value == 0.2  # 80000 / 400000
        assert roe.category == RatioCategory.PROFITABILITY
        assert "Excellent profitability" in roe.interpretation
    
    def test_return_on_assets_calculation(self):
        """Test ROA calculation."""
        ratios = self.calculator._calculate_profitability_ratios(self.sample_data)
        
        assert 'return_on_assets' in ratios
        roa = ratios['return_on_assets']
        
        assert roa.value == 0.08  # 80000 / 1000000
        assert "Good asset efficiency" in roa.interpretation
    
    def test_gross_profit_margin_calculation(self):
        """Test gross profit margin calculation."""
        ratios = self.calculator._calculate_profitability_ratios(self.sample_data)
        
        assert 'gross_profit_margin' in ratios
        gross_margin = ratios['gross_profit_margin']
        
        assert gross_margin.value == 0.4  # 320000 / 800000
        assert "Strong pricing power" in gross_margin.interpretation
    
    def test_operating_margin_calculation(self):
        """Test operating margin calculation."""
        ratios = self.calculator._calculate_profitability_ratios(self.sample_data)
        
        assert 'operating_margin' in ratios
        operating_margin = ratios['operating_margin']
        
        assert operating_margin.value == 0.2  # 160000 / 800000
        assert "Excellent operational efficiency" in operating_margin.interpretation
    
    def test_asset_turnover_calculation(self):
        """Test asset turnover calculation."""
        ratios = self.calculator._calculate_efficiency_ratios(self.sample_data)
        
        assert 'asset_turnover' in ratios
        asset_turnover = ratios['asset_turnover']
        
        assert asset_turnover.value == 0.8  # 800000 / 1000000
        assert asset_turnover.category == RatioCategory.EFFICIENCY
        assert "Moderate asset utilization" in asset_turnover.interpretation
    
    def test_receivables_turnover_calculation(self):
        """Test receivables turnover calculation."""
        ratios = self.calculator._calculate_efficiency_ratios(self.sample_data)
        
        assert 'receivables_turnover' in ratios
        receivables_turnover = ratios['receivables_turnover']
        
        assert receivables_turnover.value == pytest.approx(5.33, rel=1e-2)  # 800000 / 150000
        assert "Moderate collection efficiency" in receivables_turnover.interpretation
    
    def test_price_to_earnings_calculation(self):
        """Test P/E ratio calculation."""
        ratios = self.calculator._calculate_market_ratios(self.sample_data)
        
        assert 'price_to_earnings' in ratios
        pe_ratio = ratios['price_to_earnings']
        
        # EPS = 80000 / 24000 = 3.33, P/E = 50 / 3.33 = 15
        assert pe_ratio.value == pytest.approx(15.0, rel=1e-2)
        assert pe_ratio.category == RatioCategory.MARKET
        assert "Potentially undervalued" in pe_ratio.interpretation
    
    def test_price_to_book_calculation(self):
        """Test P/B ratio calculation."""
        ratios = self.calculator._calculate_market_ratios(self.sample_data)
        
        assert 'price_to_book' in ratios
        pb_ratio = ratios['price_to_book']
        
        assert pb_ratio.value == 3.0  # 1200000 / 400000
        assert "Premium valuation" in pb_ratio.interpretation
    
    def test_calculate_all_ratios(self):
        """Test calculation of all ratios at once."""
        all_ratios = self.calculator.calculate_all_ratios(self.sample_data)
        
        # Check that we have ratios from all categories
        categories = set(ratio.category for ratio in all_ratios.values())
        expected_categories = {
            RatioCategory.LIQUIDITY,
            RatioCategory.LEVERAGE,
            RatioCategory.PROFITABILITY,
            RatioCategory.EFFICIENCY,
            RatioCategory.MARKET
        }
        
        assert categories == expected_categories
        
        # Check specific ratios exist
        expected_ratios = [
            'current_ratio', 'quick_ratio', 'cash_ratio',
            'debt_to_equity', 'debt_ratio', 'interest_coverage',
            'return_on_equity', 'return_on_assets', 'gross_profit_margin', 'operating_margin',
            'asset_turnover', 'receivables_turnover',
            'price_to_earnings', 'price_to_book'
        ]
        
        for ratio_name in expected_ratios:
            assert ratio_name in all_ratios
            assert all_ratios[ratio_name].value is not None
    
    def test_missing_data_handling(self):
        """Test handling of missing financial data."""
        incomplete_data = FinancialData(
            total_assets=1000000,
            current_assets=None,  # Missing
            shareholders_equity=400000,
            net_income=80000
        )
        
        ratios = self.calculator.calculate_all_ratios(incomplete_data)
        
        # Should not have current ratio due to missing current_assets
        assert 'current_ratio' not in ratios
        
        # Should have ROE since we have net_income and shareholders_equity
        assert 'return_on_equity' in ratios
        assert ratios['return_on_equity'].value == 0.2
    
    def test_zero_division_handling(self):
        """Test handling of zero values that would cause division by zero."""
        zero_data = FinancialData(
            current_assets=100000,
            current_liabilities=0,  # Would cause division by zero
            total_debt=300000,
            shareholders_equity=0   # Would cause division by zero
        )
        
        ratios = self.calculator.calculate_all_ratios(zero_data)
        
        # Should not calculate ratios that would involve division by zero
        assert 'current_ratio' not in ratios
        assert 'debt_to_equity' not in ratios
    
    def test_trend_analysis(self):
        """Test trend analysis functionality."""
        # Create historical data with improving trends
        historical_data = []
        base_date = datetime.now() - timedelta(days=90)
        
        for i in range(4):
            data = FinancialData(
                total_assets=1000000,
                shareholders_equity=400000 + (i * 10000),  # Increasing equity
                net_income=80000 + (i * 5000),  # Increasing income
                period_end_date=base_date + timedelta(days=i*30)
            )
            historical_data.append(data)
        
        trend_analysis = self.calculator.calculate_trend_analysis(historical_data)
        
        assert 'return_on_equity' in trend_analysis
        roe_trend = trend_analysis['return_on_equity']
        
        assert roe_trend['trend_direction'] == 'improving'
        assert roe_trend['current_value'] > roe_trend['previous_value']
        assert roe_trend['change_percent'] > 0
    
    def test_data_validation_positive(self):
        """Test data validation with valid data."""
        is_valid, issues = self.calculator.validate_financial_data(self.sample_data)
        
        assert is_valid is True
        assert len(issues) == 0
    
    def test_data_validation_negative_values(self):
        """Test data validation with invalid negative values."""
        invalid_data = FinancialData(
            total_assets=-1000000,  # Invalid negative
            revenue=-500000,        # Invalid negative
            shareholders_equity=400000
        )
        
        is_valid, issues = self.calculator.validate_financial_data(invalid_data)
        
        assert is_valid is False
        assert "Total assets cannot be negative" in issues
        assert "Revenue cannot be negative" in issues
    
    def test_data_validation_logical_inconsistency(self):
        """Test data validation with logical inconsistencies."""
        inconsistent_data = FinancialData(
            total_assets=1000000,
            current_assets=1200000,  # Cannot exceed total assets
            total_liabilities=600000,
            current_liabilities=800000,  # Cannot exceed total liabilities
            shareholders_equity=400000
        )
        
        is_valid, issues = self.calculator.validate_financial_data(inconsistent_data)
        
        assert is_valid is False
        assert "Current assets cannot exceed total assets" in issues
        assert "Current liabilities cannot exceed total liabilities" in issues
    
    def test_data_validation_missing_required_fields(self):
        """Test data validation with missing required fields."""
        incomplete_data = FinancialData(
            total_assets=None,  # Required field missing
            revenue=None        # Required field missing
        )
        
        is_valid, issues = self.calculator.validate_financial_data(incomplete_data)
        
        assert is_valid is False
        assert "Missing required fields" in issues[0]
        assert "total_assets" in issues[0]
        assert "revenue" in issues[0]
    
    def test_ratio_interpretations(self):
        """Test various ratio interpretation ranges."""
        # Test excellent current ratio
        excellent_data = FinancialData(
            current_assets=300000,
            current_liabilities=100000
        )
        ratios = self.calculator._calculate_liquidity_ratios(excellent_data)
        assert "Strong liquidity position" in ratios['current_ratio'].interpretation
        
        # Test poor current ratio
        poor_data = FinancialData(
            current_assets=80000,
            current_liabilities=100000
        )
        ratios = self.calculator._calculate_liquidity_ratios(poor_data)
        assert "Weak liquidity position" in ratios['current_ratio'].interpretation
    
    def test_trend_direction_calculation(self):
        """Test trend direction calculation logic."""
        # Improving trend
        improving_values = [1.0, 1.2, 1.5, 1.8, 2.0]
        direction = self.calculator._calculate_trend_direction(improving_values)
        assert direction == "improving"
        
        # Declining trend
        declining_values = [2.0, 1.8, 1.5, 1.2, 1.0]
        direction = self.calculator._calculate_trend_direction(declining_values)
        assert direction == "declining"
        
        # Stable trend
        stable_values = [1.5, 1.52, 1.48, 1.51, 1.49]
        direction = self.calculator._calculate_trend_direction(stable_values)
        assert direction == "stable"
        
        # Insufficient data
        insufficient_values = [1.5]
        direction = self.calculator._calculate_trend_direction(insufficient_values)
        assert direction == "insufficient_data"


class TestFinancialData:
    """Test suite for FinancialData dataclass."""
    
    def test_financial_data_creation(self):
        """Test creation of FinancialData object."""
        data = FinancialData(
            total_assets=1000000,
            revenue=800000,
            period_end_date=datetime.now()
        )
        
        assert data.total_assets == 1000000
        assert data.revenue == 800000
        assert data.current_assets is None  # Default value
    
    def test_financial_data_defaults(self):
        """Test default values in FinancialData."""
        data = FinancialData()
        
        assert data.total_assets is None
        assert data.revenue is None
        assert data.period_end_date is None
        assert data.reporting_period is None


class TestRatioResult:
    """Test suite for RatioResult dataclass."""
    
    def test_ratio_result_creation(self):
        """Test creation of RatioResult object."""
        result = RatioResult(
            name="Current Ratio",
            value=2.0,
            category=RatioCategory.LIQUIDITY,
            description="Current Assets / Current Liabilities",
            interpretation="Strong liquidity position",
            calculation_date=datetime.now(),
            data_quality_score=1.0
        )
        
        assert result.name == "Current Ratio"
        assert result.value == 2.0
        assert result.category == RatioCategory.LIQUIDITY
        assert result.data_quality_score == 1.0