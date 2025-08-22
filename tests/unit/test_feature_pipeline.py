"""
Unit tests for Feature Normalization and Selection Pipeline.

Tests all feature processing, normalization, and selection functionality.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime
from unittest.mock import MagicMock

from src.processing.feature_pipeline import (
    FeatureNormalizer,
    PipelineConfig,
    FeatureMetadata,
    NormalizationMethod,
    ImputationMethod,
    FeatureSelectionMethod
)
from src.processing.financial_ratios import RatioResult, RatioCategory
from src.processing.technical_indicators import IndicatorResult, IndicatorType


class TestFeatureNormalizer:
    """Test suite for FeatureNormalizer class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = PipelineConfig(
            imputation_method=ImputationMethod.MEAN,
            normalization_method=NormalizationMethod.STANDARD,
            selection_method=FeatureSelectionMethod.CORRELATION,
            max_features=5,
            min_importance_threshold=0.1
        )
        self.normalizer = FeatureNormalizer(self.config)
        
        # Create sample financial ratios
        self.sample_ratios = {
            'current_ratio': RatioResult(
                name="Current Ratio", value=2.0, category=RatioCategory.LIQUIDITY,
                description="Test", interpretation="Good", calculation_date=datetime.now(),
                data_quality_score=0.9
            ),
            'debt_to_equity': RatioResult(
                name="Debt to Equity", value=0.5, category=RatioCategory.LEVERAGE,
                description="Test", interpretation="Good", calculation_date=datetime.now(),
                data_quality_score=0.8
            ),
            'return_on_equity': RatioResult(
                name="ROE", value=0.15, category=RatioCategory.PROFITABILITY,
                description="Test", interpretation="Good", calculation_date=datetime.now(),
                data_quality_score=0.95
            )
        }
        
        # Create sample technical indicators
        self.sample_indicators = {
            'rsi_14': IndicatorResult(
                name="RSI", value=65.0, indicator_type=IndicatorType.MOMENTUM,
                description="Test", interpretation="Bullish", calculation_date=datetime.now(),
                lookback_period=14, confidence_score=0.85
            ),
            'volatility_20': IndicatorResult(
                name="Volatility", value=0.25, indicator_type=IndicatorType.VOLATILITY,
                description="Test", interpretation="Moderate", calculation_date=datetime.now(),
                lookback_period=20, confidence_score=0.9
            )
        }
    
    def test_normalizer_initialization(self):
        """Test normalizer initialization with config."""
        assert self.normalizer.config.imputation_method == ImputationMethod.MEAN
        assert self.normalizer.config.normalization_method == NormalizationMethod.STANDARD
        assert self.normalizer.config.max_features == 5
        assert not self.normalizer.is_fitted
    
    def test_normalizer_default_config(self):
        """Test normalizer initialization with default config."""
        normalizer = FeatureNormalizer()
        assert normalizer.config.imputation_method == ImputationMethod.FORWARD_FILL
        assert normalizer.config.normalization_method == NormalizationMethod.STANDARD
    
    def test_combine_features(self):
        """Test combining financial ratios and technical indicators."""
        features_df = self.normalizer._combine_features(self.sample_ratios, self.sample_indicators)
        
        assert isinstance(features_df, pd.DataFrame)
        assert len(features_df) == 1  # Single row for single entity
        
        # Check that all features are present with correct prefixes
        expected_columns = ['ratio_current_ratio', 'ratio_debt_to_equity', 'ratio_return_on_equity',
                           'tech_rsi_14', 'tech_volatility_20']
        
        for col in expected_columns:
            assert col in features_df.columns
        
        # Check values
        assert features_df['ratio_current_ratio'].iloc[0] == 2.0
        assert features_df['tech_rsi_14'].iloc[0] == 65.0
    
    def test_combine_features_with_none_values(self):
        """Test combining features when some values are None."""
        ratios_with_none = self.sample_ratios.copy()
        ratios_with_none['invalid_ratio'] = RatioResult(
            name="Invalid", value=None, category=RatioCategory.LIQUIDITY,
            description="Test", interpretation="N/A", calculation_date=datetime.now(),
            data_quality_score=0.0
        )
        
        features_df = self.normalizer._combine_features(ratios_with_none, self.sample_indicators)
        
        # Should not include features with None values
        assert 'ratio_invalid_ratio' not in features_df.columns
        assert len(features_df.columns) == 5  # Only valid features
    
    def test_calculate_feature_metadata(self):
        """Test calculation of feature metadata."""
        features_df = self.normalizer._combine_features(self.sample_ratios, self.sample_indicators)
        self.normalizer._calculate_feature_metadata(features_df, self.sample_ratios, self.sample_indicators)
        
        # Check that metadata was created for all features
        assert len(self.normalizer.feature_metadata) == len(features_df.columns)
        
        # Check specific metadata
        ratio_metadata = self.normalizer.feature_metadata['ratio_current_ratio']
        assert ratio_metadata.feature_type == 'financial_ratio'
        assert ratio_metadata.category == 'liquidity'
        assert ratio_metadata.data_quality_score == 0.9
        
        tech_metadata = self.normalizer.feature_metadata['tech_rsi_14']
        assert tech_metadata.feature_type == 'technical_indicator'
        assert tech_metadata.category == 'momentum'
        assert tech_metadata.data_quality_score == 0.85
    
    def test_calculate_outlier_ratio(self):
        """Test outlier ratio calculation."""
        # Series with outliers
        series_with_outliers = pd.Series([1, 2, 3, 4, 5, 100])  # 100 is an outlier
        outlier_ratio = self.normalizer._calculate_outlier_ratio(series_with_outliers)
        assert outlier_ratio > 0
        
        # Series without outliers
        series_normal = pd.Series([1, 2, 3, 4, 5])
        outlier_ratio = self.normalizer._calculate_outlier_ratio(series_normal)
        assert outlier_ratio == 0
        
        # Series too small
        series_small = pd.Series([1, 2])
        outlier_ratio = self.normalizer._calculate_outlier_ratio(series_small)
        assert outlier_ratio == 0
    
    def test_handle_missing_values_forward_fill(self):
        """Test forward fill imputation."""
        config = PipelineConfig(imputation_method=ImputationMethod.FORWARD_FILL)
        normalizer = FeatureNormalizer(config)
        
        # Create DataFrame with missing values
        df_with_missing = pd.DataFrame({
            'feature1': [1.0, np.nan, 3.0],
            'feature2': [np.nan, 2.0, 3.0]
        })
        
        result = normalizer._handle_missing_values(df_with_missing)
        
        # Should have no missing values
        assert not result.isnull().any().any()
        assert result['feature1'].iloc[1] == 1.0  # Forward filled
        assert result['feature2'].iloc[0] == 2.0  # Backward filled (since no forward value)
    
    def test_handle_missing_values_mean(self):
        """Test mean imputation."""
        config = PipelineConfig(imputation_method=ImputationMethod.MEAN)
        normalizer = FeatureNormalizer(config)
        
        df_with_missing = pd.DataFrame({
            'feature1': [1.0, np.nan, 3.0],
            'feature2': [2.0, 4.0, np.nan]
        })
        
        result = normalizer._handle_missing_values(df_with_missing)
        
        # Should have no missing values
        assert not result.isnull().any().any()
        assert result['feature1'].iloc[1] == 2.0  # Mean of 1 and 3
        assert result['feature2'].iloc[2] == 3.0  # Mean of 2 and 4
    
    def test_handle_outliers_clip(self):
        """Test outlier handling with clipping."""
        config = PipelineConfig(
            outlier_detection_enabled=True,
            outlier_threshold_std=2.0,
            outlier_cap_method='clip'
        )
        normalizer = FeatureNormalizer(config)
        
        # Create DataFrame with outliers
        df_with_outliers = pd.DataFrame({
            'feature1': [1, 2, 3, 4, 100]  # 100 is an outlier
        })
        
        result = normalizer._handle_outliers(df_with_outliers)
        
        # Outlier should be clipped
        assert result['feature1'].max() < 100
        assert result['feature1'].max() > 4  # But not completely removed
    
    def test_handle_outliers_disabled(self):
        """Test outlier handling when disabled."""
        config = PipelineConfig(outlier_detection_enabled=False)
        normalizer = FeatureNormalizer(config)
        
        df_with_outliers = pd.DataFrame({
            'feature1': [1, 2, 3, 4, 100]
        })
        
        result = normalizer._handle_outliers(df_with_outliers)
        
        # Should be unchanged
        pd.testing.assert_frame_equal(result, df_with_outliers)
    
    def test_normalize_features_standard(self):
        """Test standard normalization."""
        config = PipelineConfig(normalization_method=NormalizationMethod.STANDARD)
        normalizer = FeatureNormalizer(config)
        
        df = pd.DataFrame({
            'feature1': [1, 2, 3, 4, 5],
            'feature2': [10, 20, 30, 40, 50]
        })
        
        result = normalizer._normalize_features(df)
        
        # Check that features are standardized (mean ≈ 0, std ≈ 1)
        assert abs(result['feature1'].mean()) < 1e-10
        assert abs(result['feature1'].std() - 1.0) < 1e-10
        assert abs(result['feature2'].mean()) < 1e-10
        assert abs(result['feature2'].std() - 1.0) < 1e-10
    
    def test_normalize_features_minmax(self):
        """Test min-max normalization."""
        config = PipelineConfig(normalization_method=NormalizationMethod.MINMAX)
        normalizer = FeatureNormalizer(config)
        
        df = pd.DataFrame({
            'feature1': [1, 2, 3, 4, 5],
            'feature2': [10, 20, 30, 40, 50]
        })
        
        result = normalizer._normalize_features(df)
        
        # Check that features are scaled to [0, 1]
        assert result['feature1'].min() == 0.0
        assert result['feature1'].max() == 1.0
        assert result['feature2'].min() == 0.0
        assert result['feature2'].max() == 1.0
    
    def test_normalize_features_quantile(self):
        """Test quantile normalization."""
        config = PipelineConfig(normalization_method=NormalizationMethod.QUANTILE)
        normalizer = FeatureNormalizer(config)
        
        df = pd.DataFrame({
            'feature1': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        })
        
        result = normalizer._normalize_features(df)
        
        # Values should be normalized based on quantiles
        assert result['feature1'].min() >= 0.0
        assert result['feature1'].max() <= 1.0
    
    def test_select_features_unsupervised(self):
        """Test unsupervised feature selection."""
        # Create features with different quality scores
        features_df = pd.DataFrame({
            'good_feature': [1, 2, 3],
            'bad_feature': [1, 1, 1],  # No variance
            'corr_feature1': [1, 2, 3],
            'corr_feature2': [1, 2, 3]  # Highly correlated with corr_feature1
        })
        
        # Set up metadata
        self.normalizer.feature_metadata = {
            'good_feature': FeatureMetadata(
                name='good_feature', feature_type='test', category='test',
                data_quality_score=0.9
            ),
            'bad_feature': FeatureMetadata(
                name='bad_feature', feature_type='test', category='test',
                data_quality_score=0.3  # Below threshold
            ),
            'corr_feature1': FeatureMetadata(
                name='corr_feature1', feature_type='test', category='test',
                data_quality_score=0.8
            ),
            'corr_feature2': FeatureMetadata(
                name='corr_feature2', feature_type='test', category='test',
                data_quality_score=0.7
            )
        }
        
        result = self.normalizer._select_features_unsupervised(features_df)
        
        # Should filter out low quality and highly correlated features
        assert 'good_feature' in result.columns
        assert 'bad_feature' not in result.columns  # Low quality
        # One of the correlated features should be removed
        assert not (('corr_feature1' in result.columns) and ('corr_feature2' in result.columns))
    
    def test_select_features_supervised(self):
        """Test supervised feature selection."""
        features_df = pd.DataFrame({
            'relevant_feature': [1, 2, 3, 4, 5],
            'irrelevant_feature': [1, 1, 1, 1, 1]  # No correlation with target
        })
        
        target_values = [1, 2, 3, 4, 5]  # Correlated with relevant_feature
        
        self.normalizer.feature_metadata = {
            'relevant_feature': FeatureMetadata(
                name='relevant_feature', feature_type='test', category='test'
            ),
            'irrelevant_feature': FeatureMetadata(
                name='irrelevant_feature', feature_type='test', category='test'
            )
        }
        
        result = self.normalizer._select_features(features_df, target_values)
        
        # Should select the relevant feature
        assert 'relevant_feature' in result.columns
        # May or may not include irrelevant feature depending on threshold
    
    def test_fit_transform_complete_pipeline(self):
        """Test complete fit_transform pipeline."""
        # Create target values for supervised selection
        target_values = [0.8, 0.7, 0.9]  # Dummy target values
        
        # Create multiple samples by duplicating data
        ratios_list = [self.sample_ratios] * 3
        indicators_list = [self.sample_indicators] * 3
        
        # For this test, we'll modify the normalizer to handle multiple samples
        # In practice, you'd call fit_transform with aggregated data
        
        result_df, metadata = self.normalizer.fit_transform(
            self.sample_ratios, 
            self.sample_indicators
        )
        
        assert isinstance(result_df, pd.DataFrame)
        assert isinstance(metadata, dict)
        assert self.normalizer.is_fitted
        assert len(self.normalizer.selected_features) > 0
    
    def test_transform_after_fit(self):
        """Test transform method after fitting."""
        # First fit the pipeline
        self.normalizer.fit_transform(self.sample_ratios, self.sample_indicators)
        
        # Then transform new data
        result = self.normalizer.transform(self.sample_ratios, self.sample_indicators)
        
        assert isinstance(result, pd.DataFrame)
        assert list(result.columns) == self.normalizer.selected_features
    
    def test_transform_before_fit_raises_error(self):
        """Test that transform raises error if called before fit."""
        with pytest.raises(ValueError, match="Pipeline must be fitted before transform"):
            self.normalizer.transform(self.sample_ratios, self.sample_indicators)
    
    def test_get_feature_importance_ranking(self):
        """Test feature importance ranking."""
        # Set up some metadata with importance scores
        self.normalizer.feature_metadata = {
            'feature1': FeatureMetadata(
                name='feature1', feature_type='test', category='test',
                importance_score=0.8
            ),
            'feature2': FeatureMetadata(
                name='feature2', feature_type='test', category='test',
                importance_score=0.6
            ),
            'feature3': FeatureMetadata(
                name='feature3', feature_type='test', category='test',
                correlation_with_target=0.9
            )
        }
        self.normalizer.selected_features = ['feature1', 'feature2', 'feature3']
        
        ranking = self.normalizer.get_feature_importance_ranking()
        
        assert len(ranking) == 3
        assert ranking[0][0] == 'feature3'  # Highest score (0.9)
        assert ranking[1][0] == 'feature1'  # Second highest (0.8)
        assert ranking[2][0] == 'feature2'  # Lowest (0.6)
    
    def test_get_pipeline_summary(self):
        """Test pipeline summary generation."""
        # Fit the pipeline first
        self.normalizer.fit_transform(self.sample_ratios, self.sample_indicators)
        
        summary = self.normalizer.get_pipeline_summary()
        
        assert 'config' in summary
        assert 'results' in summary
        assert 'quality_metrics' in summary
        
        # Check config section
        assert summary['config']['imputation_method'] == 'mean'
        assert summary['config']['normalization_method'] == 'standard'
        
        # Check results section
        assert 'total_features_processed' in summary['results']
        assert 'features_selected' in summary['results']
        assert 'selection_ratio' in summary['results']
        
        # Check quality metrics
        assert 'avg_data_quality_score' in summary['quality_metrics']


class TestPipelineConfig:
    """Test suite for PipelineConfig dataclass."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = PipelineConfig()
        
        assert config.imputation_method == ImputationMethod.FORWARD_FILL
        assert config.normalization_method == NormalizationMethod.STANDARD
        assert config.selection_method == FeatureSelectionMethod.IMPORTANCE_SCORE
        assert config.max_features is None
        assert config.min_importance_threshold == 0.01
        assert config.outlier_detection_enabled is True
    
    def test_custom_config(self):
        """Test custom configuration values."""
        config = PipelineConfig(
            imputation_method=ImputationMethod.KNN,
            normalization_method=NormalizationMethod.MINMAX,
            max_features=10,
            outlier_detection_enabled=False
        )
        
        assert config.imputation_method == ImputationMethod.KNN
        assert config.normalization_method == NormalizationMethod.MINMAX
        assert config.max_features == 10
        assert config.outlier_detection_enabled is False


class TestFeatureMetadata:
    """Test suite for FeatureMetadata dataclass."""
    
    def test_metadata_creation(self):
        """Test creation of FeatureMetadata object."""
        metadata = FeatureMetadata(
            name="test_feature",
            feature_type="financial_ratio",
            category="liquidity",
            importance_score=0.8,
            data_quality_score=0.9
        )
        
        assert metadata.name == "test_feature"
        assert metadata.feature_type == "financial_ratio"
        assert metadata.category == "liquidity"
        assert metadata.importance_score == 0.8
        assert metadata.data_quality_score == 0.9
    
    def test_metadata_defaults(self):
        """Test default values in FeatureMetadata."""
        metadata = FeatureMetadata(
            name="test_feature",
            feature_type="test",
            category="test"
        )
        
        assert metadata.importance_score is None
        assert metadata.correlation_with_target is None
        assert metadata.missing_value_ratio is None
        assert metadata.outlier_ratio is None