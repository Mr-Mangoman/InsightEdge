"""
Kaggle Notebook: Credit Scoring Model with XGBoost and SHAP Explainability

This notebook trains an XGBoost model for credit scoring with comprehensive
feature engineering and SHAP-based explainability.

To use in Kaggle:
1. Create new notebook
2. Copy this code
3. Add datasets for training
4. Run cells sequentially
"""

# Cell 1: Import Libraries
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
import xgboost as xgb
import shap
import joblib
import warnings
warnings.filterwarnings('ignore')

print("Libraries imported successfully!")

# Cell 2: Load and Explore Data
def load_and_explore_data():
    """Load credit data and perform initial exploration."""
    # In Kaggle, replace with actual dataset loading
    # df = pd.read_csv('/kaggle/input/credit-data/credit_data.csv')
    
    # For demonstration, create synthetic data
    np.random.seed(42)
    n_samples = 10000
    
    # Generate synthetic credit features
    data = {
        # Financial Ratios
        'current_ratio': np.random.normal(1.5, 0.5, n_samples),
        'debt_to_equity': np.random.exponential(0.5, n_samples),
        'return_on_equity': np.random.normal(0.12, 0.08, n_samples),
        'return_on_assets': np.random.normal(0.06, 0.04, n_samples),
        'interest_coverage': np.random.exponential(5, n_samples),
        'asset_turnover': np.random.normal(1.2, 0.4, n_samples),
        'gross_margin': np.random.beta(2, 3, n_samples),
        'operating_margin': np.random.beta(2, 5, n_samples),
        
        # Technical Indicators
        'rsi_14': np.random.uniform(20, 80, n_samples),
        'volatility_20': np.random.exponential(0.3, n_samples),
        'price_momentum': np.random.normal(0, 0.1, n_samples),
        'volume_trend': np.random.normal(0, 0.2, n_samples),
        
        # Market Data
        'market_cap': np.random.lognormal(15, 2, n_samples),
        'pe_ratio': np.random.exponential(15, n_samples),
        'pb_ratio': np.random.exponential(2, n_samples),
        
        # Event Impact Scores
        'leadership_risk': np.random.normal(0, 0.3, n_samples),
        'financial_event_impact': np.random.normal(0, 0.4, n_samples),
        'operational_risk': np.random.normal(0, 0.2, n_samples),
        'regulatory_risk': np.random.normal(0, 0.1, n_samples),
        
        # Company characteristics
        'company_age': np.random.exponential(10, n_samples),
        'industry_risk': np.random.choice([0, 1, 2], n_samples, p=[0.6, 0.3, 0.1]),
        'company_size': np.random.choice([0, 1, 2], n_samples, p=[0.4, 0.4, 0.2])
    }
    
    df = pd.DataFrame(data)
    
    # Create target variable (credit score 0-100, then convert to risk categories)
    # Higher financial health = higher credit score
    credit_score = (
        50 +  # Base score
        df['current_ratio'] * 5 +
        (1 / (df['debt_to_equity'] + 0.1)) * 10 +
        df['return_on_equity'] * 100 +
        df['interest_coverage'] * 2 +
        df['gross_margin'] * 20 +
        np.random.normal(0, 5, n_samples)  # Add noise
    )
    
    # Adjust for negative impacts
    credit_score -= abs(df['leadership_risk']) * 20
    credit_score -= abs(df['financial_event_impact']) * 15
    credit_score -= df['volatility_20'] * 30
    
    # Clamp to 0-100 range
    credit_score = np.clip(credit_score, 0, 100)
    df['credit_score'] = credit_score
    
    # Create risk categories
    df['risk_category'] = pd.cut(credit_score, 
                                bins=[0, 30, 50, 70, 100], 
                                labels=['High Risk', 'Medium Risk', 'Low Risk', 'Very Low Risk'])
    
    # Binary target for classification (1 = Good Credit, 0 = Poor Credit)
    df['good_credit'] = (credit_score >= 50).astype(int)
    
    print(f"Dataset shape: {df.shape}")
    print(f"Credit score distribution:")
    print(df['risk_category'].value_counts())
    print(f"Good credit ratio: {df['good_credit'].mean():.2%}")
    
    return df

df = load_and_explore_data()

# Cell 3: Feature Engineering
def engineer_features(df):
    """Create additional engineered features."""
    df_eng = df.copy()
    
    # Ratio combinations
    df_eng['profitability_score'] = (df_eng['return_on_equity'] + df_eng['return_on_assets']) / 2
    df_eng['liquidity_score'] = df_eng['current_ratio'] / (df_eng['debt_to_equity'] + 0.1)
    df_eng['efficiency_score'] = df_eng['asset_turnover'] * df_eng['gross_margin']
    
    # Risk aggregations
    df_eng['total_event_risk'] = (
        abs(df_eng['leadership_risk']) + 
        abs(df_eng['financial_event_impact']) + 
        abs(df_eng['operational_risk']) + 
        abs(df_eng['regulatory_risk'])
    )
    
    # Market indicators
    df_eng['valuation_score'] = 1 / (df_eng['pe_ratio'] + df_eng['pb_ratio'] + 1)
    df_eng['market_stability'] = 1 / (df_eng['volatility_20'] + 0.1)
    
    # Interaction features
    df_eng['roe_stability'] = df_eng['return_on_equity'] * df_eng['market_stability']
    df_eng['size_efficiency'] = df_eng['company_size'] * df_eng['efficiency_score']
    
    # Log transforms for skewed features
    df_eng['log_market_cap'] = np.log1p(df_eng['market_cap'])
    df_eng['log_company_age'] = np.log1p(df_eng['company_age'])
    
    print(f"Engineered features added. New shape: {df_eng.shape}")
    return df_eng

df_engineered = engineer_features(df)

# Cell 4: Data Preprocessing
def preprocess_data(df, target_col='good_credit'):
    """Preprocess data for model training."""
    # Separate features and target
    feature_cols = [col for col in df.columns if col not in [target_col, 'credit_score', 'risk_category']]
    X = df[feature_cols].copy()
    y = df[target_col].copy()
    
    # Handle missing values (if any)
    X = X.fillna(X.median())
    
    # Remove outliers using IQR method
    for col in X.select_dtypes(include=[np.number]).columns:
        Q1 = X[col].quantile(0.25)
        Q3 = X[col].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        X[col] = X[col].clip(lower_bound, upper_bound)
    
    print(f"Features shape: {X.shape}")
    print(f"Target distribution: {y.value_counts().to_dict()}")
    
    return X, y, feature_cols

X, y, feature_names = preprocess_data(df_engineered)

# Cell 5: Train-Test Split and Model Training
def train_xgboost_model(X, y, feature_names):
    """Train XGBoost model with hyperparameter tuning."""
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print(f"Training set: {X_train.shape}, Test set: {X_test.shape}")
    
    # Define parameter grid for tuning
    param_grid = {
        'n_estimators': [100, 200, 300],
        'max_depth': [3, 4, 5, 6],
        'learning_rate': [0.01, 0.1, 0.2],
        'subsample': [0.8, 0.9, 1.0],
        'colsample_bytree': [0.8, 0.9, 1.0]
    }
    
    # Initialize XGBoost classifier
    xgb_model = xgb.XGBClassifier(
        objective='binary:logistic',
        random_state=42,
        n_jobs=-1
    )
    
    # Perform grid search with cross-validation
    print("Performing hyperparameter tuning...")
    grid_search = GridSearchCV(
        xgb_model, 
        param_grid, 
        cv=5, 
        scoring='roc_auc',
        n_jobs=-1,
        verbose=1
    )
    
    grid_search.fit(X_train, y_train)
    
    # Get best model
    best_model = grid_search.best_estimator_
    
    print(f"Best parameters: {grid_search.best_params_}")
    print(f"Best CV score: {grid_search.best_score_:.4f}")
    
    # Train final model on full training set
    best_model.fit(X_train, y_train)
    
    # Make predictions
    y_pred = best_model.predict(X_test)
    y_pred_proba = best_model.predict_proba(X_test)[:, 1]
    
    # Calculate metrics
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'precision': precision_score(y_test, y_pred),
        'recall': recall_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'roc_auc': roc_auc_score(y_test, y_pred_proba)
    }
    
    print("\nModel Performance:")
    for metric, value in metrics.items():
        print(f"{metric.upper()}: {value:.4f}")
    
    return best_model, X_test, y_test, y_pred_proba, metrics

model, X_test, y_test, y_pred_proba, metrics = train_xgboost_model(X, y, feature_names)

# Cell 6: SHAP Explainability Analysis
def analyze_model_explainability(model, X_test, feature_names):
    """Analyze model explainability using SHAP."""
    print("Calculating SHAP values...")
    
    # Create SHAP explainer
    explainer = shap.TreeExplainer(model)
    
    # Calculate SHAP values for test set (sample for performance)
    sample_size = min(1000, len(X_test))
    X_sample = X_test.sample(n=sample_size, random_state=42)
    shap_values = explainer.shap_values(X_sample)
    
    # Feature importance plot
    plt.figure(figsize=(10, 8))
    shap.summary_plot(shap_values, X_sample, feature_names=feature_names, show=False)
    plt.title("SHAP Feature Importance Summary")
    plt.tight_layout()
    plt.show()
    
    # Feature importance bar plot
    plt.figure(figsize=(10, 6))
    shap.summary_plot(shap_values, X_sample, feature_names=feature_names, plot_type="bar", show=False)
    plt.title("SHAP Feature Importance (Bar Plot)")
    plt.tight_layout()
    plt.show()
    
    # Calculate mean absolute SHAP values for feature ranking
    mean_shap_values = np.abs(shap_values).mean(axis=0)
    feature_importance_df = pd.DataFrame({
        'feature': feature_names,
        'importance': mean_shap_values
    }).sort_values('importance', ascending=False)
    
    print("\nTop 10 Most Important Features:")
    print(feature_importance_df.head(10))
    
    return explainer, shap_values, feature_importance_df

explainer, shap_values, feature_importance = analyze_model_explainability(model, X_test, feature_names)

# Cell 7: Model Validation and Cross-Validation
def validate_model(model, X, y):
    """Perform comprehensive model validation."""
    print("Performing cross-validation...")
    
    # Cross-validation scores
    cv_scores = cross_val_score(model, X, y, cv=5, scoring='roc_auc')
    
    print(f"Cross-validation ROC-AUC scores: {cv_scores}")
    print(f"Mean CV ROC-AUC: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
    
    # Feature importance from model
    feature_importance_xgb = pd.DataFrame({
        'feature': feature_names,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("\nXGBoost Feature Importance (Top 10):")
    print(feature_importance_xgb.head(10))
    
    return cv_scores, feature_importance_xgb

cv_scores, xgb_importance = validate_model(model, X, y)

# Cell 8: Model Export and API Preparation
def prepare_model_for_api(model, explainer, feature_names, feature_importance):
    """Prepare model artifacts for API deployment."""
    
    # Save model
    model_artifacts = {
        'model': model,
        'explainer': explainer,
        'feature_names': feature_names,
        'feature_importance': feature_importance.to_dict('records'),
        'model_version': '1.0',
        'training_date': pd.Timestamp.now().isoformat(),
        'performance_metrics': metrics
    }
    
    # In Kaggle, save to output directory
    # joblib.dump(model_artifacts, '/kaggle/working/credit_scoring_model.pkl')
    
    print("Model artifacts prepared for API deployment")
    print(f"Model version: {model_artifacts['model_version']}")
    print(f"Training date: {model_artifacts['training_date']}")
    
    return model_artifacts

model_artifacts = prepare_model_for_api(model, explainer, feature_names, feature_importance)

# Cell 9: Prediction Function for API
def predict_credit_score(features_dict, model_artifacts):
    """
    Predict credit score and provide explanations.
    
    This function will be used by the API service.
    """
    model = model_artifacts['model']
    explainer = model_artifacts['explainer']
    feature_names = model_artifacts['feature_names']
    
    # Convert features to DataFrame
    features_df = pd.DataFrame([features_dict])
    
    # Ensure all required features are present
    for feature in feature_names:
        if feature not in features_df.columns:
            features_df[feature] = 0  # Default value for missing features
    
    # Reorder columns to match training data
    features_df = features_df[feature_names]
    
    # Make prediction
    probability = model.predict_proba(features_df)[0, 1]
    credit_score = int(probability * 100)  # Convert to 0-100 scale
    
    # Calculate SHAP values for explanation
    shap_values = explainer.shap_values(features_df)[0]
    
    # Create explanation
    explanations = []
    for i, (feature, shap_val) in enumerate(zip(feature_names, shap_values)):
        explanations.append({
            'feature': feature,
            'value': features_df.iloc[0, i],
            'shap_value': float(shap_val),
            'contribution': 'positive' if shap_val > 0 else 'negative'
        })
    
    # Sort by absolute SHAP value
    explanations.sort(key=lambda x: abs(x['shap_value']), reverse=True)
    
    return {
        'credit_score': credit_score,
        'probability': float(probability),
        'risk_level': 'Low' if credit_score >= 70 else 'Medium' if credit_score >= 50 else 'High',
        'top_factors': explanations[:5],  # Top 5 contributing factors
        'model_version': model_artifacts['model_version']
    }

# Cell 10: Test Prediction Function
def test_prediction_function():
    """Test the prediction function with sample data."""
    
    # Sample feature values
    sample_features = {
        'current_ratio': 1.8,
        'debt_to_equity': 0.4,
        'return_on_equity': 0.15,
        'return_on_assets': 0.08,
        'interest_coverage': 8.5,
        'asset_turnover': 1.3,
        'gross_margin': 0.35,
        'operating_margin': 0.12,
        'rsi_14': 55.0,
        'volatility_20': 0.25,
        'price_momentum': 0.02,
        'volume_trend': 0.1,
        'market_cap': 5000000000,
        'pe_ratio': 18.5,
        'pb_ratio': 2.1,
        'leadership_risk': -0.1,
        'financial_event_impact': 0.05,
        'operational_risk': -0.05,
        'regulatory_risk': 0.0,
        'company_age': 15,
        'industry_risk': 1,
        'company_size': 2,
        'profitability_score': 0.115,
        'liquidity_score': 4.5,
        'efficiency_score': 0.455,
        'total_event_risk': 0.2,
        'valuation_score': 0.048,
        'market_stability': 4.0,
        'roe_stability': 0.6,
        'size_efficiency': 0.91,
        'log_market_cap': 22.33,
        'log_company_age': 2.77
    }
    
    # Make prediction
    result = predict_credit_score(sample_features, model_artifacts)
    
    print("Sample Prediction Result:")
    print(f"Credit Score: {result['credit_score']}")
    print(f"Risk Level: {result['risk_level']}")
    print(f"Probability: {result['probability']:.4f}")
    print("\nTop Contributing Factors:")
    for factor in result['top_factors']:
        print(f"  {factor['feature']}: {factor['shap_value']:.4f} ({factor['contribution']})")
    
    return result

test_result = test_prediction_function()

print("\n" + "="*50)
print("KAGGLE NOTEBOOK EXECUTION COMPLETE")
print("="*50)
print(f"Model trained with {len(feature_names)} features")
print(f"ROC-AUC Score: {metrics['roc_auc']:.4f}")
print(f"Model ready for API integration")
print("="*50)