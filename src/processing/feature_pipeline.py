"""
Feature Normalization and Selection Pipeline for InsightEdge Credit Intelligence Platform.

This module provides comprehensive feature engineering, normalization, and selection
capabilities for machine learning model input preparation.
"""

from typing import Dict, List, Optional, Tuple, Union, Any
from dataclasses import dataclass
from datetime import datetime
import pandas as pd
import numpy as np
from enum import Enum
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sklearn.feature_selection import SelectKBest, f_classif, mutual_info_classif
from sklearn.impute import SimpleImputer, KNNImputer
import warnings

from .financial_ratios import FinancialRatioCalculator, RatioResult
from .technical_indicators import TechnicalIndicatorEngine, IndicatorResult


class NormalizationMethod(Enum):
    """Available normalization methods."""
    STANDARD = "standard"  # Z-score normalization
    MINMAX = "minmax"     # Min-max scaling to [0,1]
    ROBUST = "robust"     # Robust scaling using median and IQR
    QUANTILE = "quantile" # Quantile-based normalization


class ImputationMethod(Enum):
    """Available imputation methods for missing values."""
    FORWARD_FILL = "forward_fill"
    BACKWARD_FILL = "backward_fill"
    MEAN = "mean"
    MEDIAN = "median"
    MODE = "mode"
    KNN = "knn"
    INTERPOLATE = "interpolate"


class FeatureSelectionMethod(Enum):
    """Available feature selection methods."""
    CORRELATION = "correlation"
    MUTUAL_INFO = "mutual_info"
    F_SCORE = "f_score"
    IMPORTANCE_SCORE = "importance_score"
    VARIANCE_THRESHOLD = "variance_threshold"


@dataclass
class FeatureMetadata:
    """Metadata for a feature including its properties and quality metrics."""
    name: str
    feature_type: str  # 'financial_ratio', 'technical_indicator', 'derived'
    category: str
    importance_score: Optional[float] = None
    correlation_with_target: Optional[float] = None
    missing_value_ratio: Optional[float] = None
    outlier_ratio: Optional[float] = None
    data_quality_score: Optional[float] = None
    normalization_applied: Optional[str] = None
    imputation_applied: Optional[str] = None


@dataclass
class PipelineConfig:
    """Configuration for the feature processing pipeline."""
    # Imputation settings
    imputation_method: ImputationMethod = ImputationMethod.FORWARD_FILL
    knn_neighbors: int = 5
    
    # Normalization settings
    normalization_method: NormalizationMethod = NormalizationMethod.STANDARD
    
    # Feature selection settings
    selection_method: FeatureSelectionMethod = FeatureSelectionMethod.IMPORTANCE_SCORE
    max_features: Optional[int] = None
    min_importance_threshold: float = 0.01
    max_correlation_threshold: float = 0.95
    min_variance_threshold: float = 0.01
    
    # Outlier handling
    outlier_detection_enabled: bool = True
    outlier_threshold_std: float = 3.0
    outlier_cap_method: str = "clip"  # 'clip', 'remove', 'transform'
    
    # Quality thresholds
    min_data_quality_score: float = 0.5
    max_missing_ratio: float = 0.3


class FeatureNormalizer:
    """
    Comprehensive feature normalization and preprocessing pipeline.
    
    Handles missing value imputation, outlier detection, normalization,
    and feature selection for credit scoring model input.
    """
    
    def __init__(self, config: Optional[PipelineConfig] = None):
        """
        Initialize the feature normalizer.
        
        Args:
            config: Pipeline configuration settings
        """
        self.config = config or PipelineConfig()
        self.scalers = {}
        self.imputers = {}
        self.feature_metadata = {}
        self.selected_features = []
        self.is_fitted = False
        
        # Initialize components
        self.ratio_calculator = FinancialRatioCalculator()
        
    def fit_transform(self, 
                     financial_ratios: Dict[str, RatioResult],
                     technical_indicators: Dict[str, IndicatorResult],
                     target_values: Optional[List[float]] = None) -> Tuple[pd.DataFrame, Dict[str, FeatureMetadata]]:
        """
        Fit the pipeline and transform features.
        
        Args:
            financial_ratios: Dictionary of calculated financial ratios
            technical_indicators: Dictionary of calculated technical indicators
            target_values: Optional target values for supervised feature selection
            
        Returns:
            Tuple of (normalized_features_df, feature_metadata_dict)
        """
        # Combine all features into a single DataFrame
        features_df = self._combine_features(financial_ratios, technical_indicators)
        
        # Calculate feature metadata
        self._calculate_feature_metadata(features_df, financial_ratios, technical_indicators)
        
        # Handle missing values
        features_df = self._handle_missing_values(features_df)
        
        # Detect and handle outliers
        features_df = self._handle_outliers(features_df)
        
        # Normalize features
        features_df = self._normalize_features(features_df)
        
        # Select features
        if target_values is not None:
            features_df = self._select_features(features_df, target_values)
        else:
            features_df = self._select_features_unsupervised(features_df)
        
        self.is_fitted = True
        return features_df, self.feature_metadata
    
    def transform(self,
                 financial_ratios: Dict[str, RatioResult],
                 technical_indicators: Dict[str, IndicatorResult]) -> pd.DataFrame:
        """
        Transform new data using fitted pipeline.
        
        Args:
            financial_ratios: Dictionary of calculated financial ratios
            technical_indicators: Dictionary of calculated technical indicators
            
        Returns:
            Normalized and selected features DataFrame
        """
        if not self.is_fitted:
            raise ValueError("Pipeline must be fitted before transform")
        
        # Combine features
        features_df = self._combine_features(financial_ratios, technical_indicators)
        
        # Apply same transformations as during fit
        features_df = self._handle_missing_values(features_df, fit_mode=False)
        features_df = self._handle_outliers(features_df, fit_mode=False)
        features_df = self._normalize_features(features_df, fit_mode=False)
        
        # Select only the features that were selected during fit
        features_df = features_df[self.selected_features]
        
        return features_df
    
    def _combine_features(self,
                         financial_ratios: Dict[str, RatioResult],
                         technical_indicators: Dict[str, IndicatorResult]) -> pd.DataFrame:
        """Combine financial ratios and technical indicators into a single DataFrame."""
        features = {}
        
        # Add financial ratios
        for name, ratio in financial_ratios.items():
            if ratio.value is not None:
                features[f"ratio_{name}"] = ratio.value
        
        # Add technical indicators
        for name, indicator in technical_indicators.items():
            if indicator.value is not None:
                features[f"tech_{name}"] = indicator.value
        
        # Create DataFrame with single row (for single entity)
        df = pd.DataFrame([features])
        return df
    
    def _calculate_feature_metadata(self,
                                  features_df: pd.DataFrame,
                                  financial_ratios: Dict[str, RatioResult],
                                  technical_indicators: Dict[str, IndicatorResult]):
        """Calculate metadata for each feature."""
        self.feature_metadata = {}
        
        for column in features_df.columns:
            if column.startswith('ratio_'):
                ratio_name = column[6:]  # Remove 'ratio_' prefix
                if ratio_name in financial_ratios:
                    ratio = financial_ratios[ratio_name]
                    self.feature_metadata[column] = FeatureMetadata(
                        name=column,
                        feature_type='financial_ratio',
                        category=ratio.category.value,
                        data_quality_score=ratio.data_quality_score,
                        missing_value_ratio=features_df[column].isnull().mean(),
                        outlier_ratio=self._calculate_outlier_ratio(features_df[column])
                    )
            
            elif column.startswith('tech_'):
                indicator_name = column[5:]  # Remove 'tech_' prefix
                if indicator_name in technical_indicators:
                    indicator = technical_indicators[indicator_name]
                    self.feature_metadata[column] = FeatureMetadata(
                        name=column,
                        feature_type='technical_indicator',
                        category=indicator.indicator_type.value,
                        data_quality_score=indicator.confidence_score,
                        missing_value_ratio=features_df[column].isnull().mean(),
                        outlier_ratio=self._calculate_outlier_ratio(features_df[column])
                    )
    
    def _calculate_outlier_ratio(self, series: pd.Series) -> float:
        """Calculate the ratio of outliers in a series using IQR method."""
        if len(series.dropna()) < 4:
            return 0.0
        
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        outliers = (series < lower_bound) | (series > upper_bound)
        return outliers.sum() / len(series)
    
    def _handle_missing_values(self, features_df: pd.DataFrame, fit_mode: bool = True) -> pd.DataFrame:
        """Handle missing values using the configured imputation method."""
        if features_df.isnull().sum().sum() == 0:
            return features_df
        
        method = self.config.imputation_method
        
        if method == ImputationMethod.FORWARD_FILL:
            return features_df.fillna(method='ffill').fillna(method='bfill')
        
        elif method == ImputationMethod.BACKWARD_FILL:
            return features_df.fillna(method='bfill').fillna(method='ffill')
        
        elif method == ImputationMethod.INTERPOLATE:
            return features_df.interpolate().fillna(method='bfill').fillna(method='ffill')
        
        elif method in [ImputationMethod.MEAN, ImputationMethod.MEDIAN, ImputationMethod.MODE]:
            strategy_map = {
                ImputationMethod.MEAN: 'mean',
                ImputationMethod.MEDIAN: 'median',
                ImputationMethod.MODE: 'most_frequent'
            }
            
            if fit_mode:
                imputer = SimpleImputer(strategy=strategy_map[method])
                transformed = imputer.fit_transform(features_df)
                self.imputers['simple'] = imputer
            else:
                imputer = self.imputers.get('simple')
                if imputer is None:
                    # Fallback to mean imputation
                    return features_df.fillna(features_df.mean())
                transformed = imputer.transform(features_df)
            
            return pd.DataFrame(transformed, columns=features_df.columns, index=features_df.index)
        
        elif method == ImputationMethod.KNN:
            if fit_mode:
                imputer = KNNImputer(n_neighbors=self.config.knn_neighbors)
                transformed = imputer.fit_transform(features_df)
                self.imputers['knn'] = imputer
            else:
                imputer = self.imputers.get('knn')
                if imputer is None:
                    # Fallback to mean imputation
                    return features_df.fillna(features_df.mean())
                transformed = imputer.transform(features_df)
            
            return pd.DataFrame(transformed, columns=features_df.columns, index=features_df.index)
        
        return features_df
    
    def _handle_outliers(self, features_df: pd.DataFrame, fit_mode: bool = True) -> pd.DataFrame:
        """Detect and handle outliers in the features."""
        if not self.config.outlier_detection_enabled:
            return features_df
        
        processed_df = features_df.copy()
        
        for column in features_df.columns:
            series = features_df[column]
            
            if series.dtype in ['int64', 'float64'] and not series.isnull().all():
                # Z-score based outlier detection
                z_scores = np.abs((series - series.mean()) / series.std())
                outliers = z_scores > self.config.outlier_threshold_std
                
                if outliers.any():
                    if self.config.outlier_cap_method == 'clip':
                        # Clip to mean ± threshold * std
                        lower_bound = series.mean() - self.config.outlier_threshold_std * series.std()
                        upper_bound = series.mean() + self.config.outlier_threshold_std * series.std()
                        processed_df[column] = series.clip(lower_bound, upper_bound)
                    
                    elif self.config.outlier_cap_method == 'transform':
                        # Log transform for positive values
                        if (series > 0).all():
                            processed_df[column] = np.log1p(series)
                    
                    # Update metadata
                    if column in self.feature_metadata:
                        self.feature_metadata[column].outlier_ratio = outliers.mean()
        
        return processed_df
    
    def _normalize_features(self, features_df: pd.DataFrame, fit_mode: bool = True) -> pd.DataFrame:
        """Normalize features using the configured normalization method."""
        method = self.config.normalization_method
        
        scaler_map = {
            NormalizationMethod.STANDARD: StandardScaler(),
            NormalizationMethod.MINMAX: MinMaxScaler(),
            NormalizationMethod.ROBUST: RobustScaler()
        }
        
        if method == NormalizationMethod.QUANTILE:
            # Custom quantile normalization
            if fit_mode:
                quantiles = {}
                for column in features_df.columns:
                    if features_df[column].dtype in ['int64', 'float64']:
                        quantiles[column] = features_df[column].quantile([0.25, 0.5, 0.75]).to_dict()
                self.scalers['quantiles'] = quantiles
            
            normalized_df = features_df.copy()
            quantiles = self.scalers.get('quantiles', {})
            
            for column in features_df.columns:
                if column in quantiles:
                    q25, q50, q75 = quantiles[column][0.25], quantiles[column][0.5], quantiles[column][0.75]
                    # Normalize to [0, 1] based on quantiles
                    normalized_df[column] = (features_df[column] - q25) / (q75 - q25)
                    normalized_df[column] = normalized_df[column].clip(0, 1)
            
            return normalized_df
        
        else:
            scaler = scaler_map[method]
            
            if fit_mode:
                normalized_values = scaler.fit_transform(features_df)
                self.scalers['main'] = scaler
            else:
                scaler = self.scalers.get('main')
                if scaler is None:
                    # Fallback to no normalization
                    return features_df
                normalized_values = scaler.transform(features_df)
            
            normalized_df = pd.DataFrame(
                normalized_values, 
                columns=features_df.columns, 
                index=features_df.index
            )
            
            # Update metadata
            for column in features_df.columns:
                if column in self.feature_metadata:
                    self.feature_metadata[column].normalization_applied = method.value
            
            return normalized_df
    
    def _select_features_unsupervised(self, features_df: pd.DataFrame) -> pd.DataFrame:
        """Select features using unsupervised methods."""
        selected_features = []
        
        # Filter by data quality
        for column in features_df.columns:
            metadata = self.feature_metadata.get(column)
            if metadata and metadata.data_quality_score is not None:
                if metadata.data_quality_score >= self.config.min_data_quality_score:
                    selected_features.append(column)
            else:
                selected_features.append(column)  # Include if no quality score available
        
        # Filter by variance threshold
        if self.config.min_variance_threshold > 0:
            variances = features_df[selected_features].var()
            selected_features = [col for col in selected_features 
                               if variances[col] >= self.config.min_variance_threshold]
        
        # Filter by correlation (remove highly correlated features)
        if len(selected_features) > 1:
            corr_matrix = features_df[selected_features].corr().abs()
            
            # Find pairs of highly correlated features
            high_corr_pairs = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    if corr_matrix.iloc[i, j] > self.config.max_correlation_threshold:
                        high_corr_pairs.append((corr_matrix.columns[i], corr_matrix.columns[j]))
            
            # Remove one feature from each highly correlated pair
            features_to_remove = set()
            for feat1, feat2 in high_corr_pairs:
                # Keep the feature with higher data quality score
                meta1 = self.feature_metadata.get(feat1)
                meta2 = self.feature_metadata.get(feat2)
                
                if meta1 and meta2:
                    if meta1.data_quality_score < meta2.data_quality_score:
                        features_to_remove.add(feat1)
                    else:
                        features_to_remove.add(feat2)
                else:
                    features_to_remove.add(feat2)  # Arbitrary choice
            
            selected_features = [col for col in selected_features if col not in features_to_remove]
        
        # Limit number of features if specified
        if self.config.max_features and len(selected_features) > self.config.max_features:
            # Sort by data quality score and take top features
            feature_scores = []
            for col in selected_features:
                metadata = self.feature_metadata.get(col)
                score = metadata.data_quality_score if metadata else 0.5
                feature_scores.append((col, score))
            
            feature_scores.sort(key=lambda x: x[1], reverse=True)
            selected_features = [col for col, _ in feature_scores[:self.config.max_features]]
        
        self.selected_features = selected_features
        return features_df[selected_features]
    
    def _select_features(self, features_df: pd.DataFrame, target_values: List[float]) -> pd.DataFrame:
        """Select features using supervised methods with target values."""
        if len(target_values) != len(features_df):
            raise ValueError("Target values length must match features DataFrame length")
        
        method = self.config.selection_method
        
        if method == FeatureSelectionMethod.F_SCORE:
            selector = SelectKBest(score_func=f_classif, k='all')
            selector.fit(features_df, target_values)
            
            # Get feature scores and select based on threshold
            scores = selector.scores_
            selected_features = []
            for i, (col, score) in enumerate(zip(features_df.columns, scores)):
                if not np.isnan(score) and score > self.config.min_importance_threshold:
                    selected_features.append(col)
                    if col in self.feature_metadata:
                        self.feature_metadata[col].importance_score = score
        
        elif method == FeatureSelectionMethod.MUTUAL_INFO:
            selector = SelectKBest(score_func=mutual_info_classif, k='all')
            selector.fit(features_df, target_values)
            
            scores = selector.scores_
            selected_features = []
            for i, (col, score) in enumerate(zip(features_df.columns, scores)):
                if not np.isnan(score) and score > self.config.min_importance_threshold:
                    selected_features.append(col)
                    if col in self.feature_metadata:
                        self.feature_metadata[col].importance_score = score
        
        elif method == FeatureSelectionMethod.CORRELATION:
            # Select features based on correlation with target
            correlations = features_df.corrwith(pd.Series(target_values))
            selected_features = []
            for col, corr in correlations.items():
                if not np.isnan(corr) and abs(corr) > self.config.min_importance_threshold:
                    selected_features.append(col)
                    if col in self.feature_metadata:
                        self.feature_metadata[col].correlation_with_target = corr
        
        else:
            # Fallback to unsupervised selection
            return self._select_features_unsupervised(features_df)
        
        # Limit number of features if specified
        if self.config.max_features and len(selected_features) > self.config.max_features:
            # Sort by importance/correlation and take top features
            feature_scores = []
            for col in selected_features:
                metadata = self.feature_metadata.get(col)
                if metadata:
                    score = metadata.importance_score or abs(metadata.correlation_with_target or 0)
                else:
                    score = 0
                feature_scores.append((col, score))
            
            feature_scores.sort(key=lambda x: x[1], reverse=True)
            selected_features = [col for col, _ in feature_scores[:self.config.max_features]]
        
        self.selected_features = selected_features
        return features_df[selected_features]
    
    def get_feature_importance_ranking(self) -> List[Tuple[str, float]]:
        """Get features ranked by importance score."""
        feature_scores = []
        
        for col, metadata in self.feature_metadata.items():
            if col in self.selected_features:
                score = metadata.importance_score or metadata.correlation_with_target or 0
                if metadata.correlation_with_target:
                    score = abs(score)
                feature_scores.append((col, score))
        
        feature_scores.sort(key=lambda x: x[1], reverse=True)
        return feature_scores
    
    def get_pipeline_summary(self) -> Dict[str, Any]:
        """Get a summary of the pipeline configuration and results."""
        return {
            'config': {
                'imputation_method': self.config.imputation_method.value,
                'normalization_method': self.config.normalization_method.value,
                'selection_method': self.config.selection_method.value,
                'max_features': self.config.max_features,
                'outlier_detection': self.config.outlier_detection_enabled
            },
            'results': {
                'total_features_processed': len(self.feature_metadata),
                'features_selected': len(self.selected_features),
                'selection_ratio': len(self.selected_features) / len(self.feature_metadata) if self.feature_metadata else 0,
                'selected_features': self.selected_features,
                'feature_importance_ranking': self.get_feature_importance_ranking()
            },
            'quality_metrics': {
                'avg_data_quality_score': np.mean([m.data_quality_score for m in self.feature_metadata.values() 
                                                  if m.data_quality_score is not None]),
                'avg_missing_ratio': np.mean([m.missing_value_ratio for m in self.feature_metadata.values() 
                                            if m.missing_value_ratio is not None]),
                'avg_outlier_ratio': np.mean([m.outlier_ratio for m in self.feature_metadata.values() 
                                            if m.outlier_ratio is not None])
            }
        }