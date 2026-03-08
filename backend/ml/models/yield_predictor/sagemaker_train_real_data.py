"""
SageMaker Training Script for Real ICRISAT Data
Adapted to work with the actual data structure from ICRISAT
"""
import argparse
import json
import os
import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import r2_score, mean_absolute_percentage_error, mean_squared_error

# Feature configuration - adapted to our actual data
CATEGORICAL_FEATURES = ['crop_type', 'season']
NUMERICAL_FEATURES = [
    'soil_ph', 'soil_oc', 'soil_ec',  # Soil properties (renamed from soil_organic_carbon)
    'rainfall_mm', 'avg_temperature_c', 'rainfall_cv',  # Weather
    'irrigation_available', 'fertilizer_kg_per_ha',  # Management
    'marginal_farmers', 'small_farmers', 'large_farmers',  # Farm structure
    'agricultural_laborers', 'total_population',  # Demographics
    'road_length_km', 'total_markets',  # Infrastructure
]
TARGET = 'yield_tons_per_ha'

def train(args):
    """Training function for SageMaker"""
    print("=" * 60)
    print("GRAMSENSE AI - YIELD PREDICTOR TRAINING")
    print("=" * 60)
    
    print("\n📂 Loading training data...")
    # Try different possible filenames
    possible_files = [
        'training_dataset_train.csv',
        'yield_training_data.csv',
        'train.csv'
    ]
    
    train_data = None
    for filename in possible_files:
        filepath = os.path.join(args.train, filename)
        if os.path.exists(filepath):
            print(f"   Found: {filename}")
            train_data = pd.read_csv(filepath)
            break
    
    if train_data is None:
        # List available files
        print(f"   Available files in {args.train}:")
        for f in os.listdir(args.train):
            print(f"     - {f}")
        raise FileNotFoundError(f"No training data found in {args.train}")
    
    print(f"   Loaded {len(train_data)} records")
    print(f"   Columns: {list(train_data.columns)}")
    
    # Verify required columns exist
    required_cols = CATEGORICAL_FEATURES + NUMERICAL_FEATURES + [TARGET]
    missing_cols = [col for col in required_cols if col not in train_data.columns]
    
    if missing_cols:
        print(f"\n❌ Missing required columns: {missing_cols}")
        print(f"   Available columns: {list(train_data.columns)}")
        raise ValueError(f"Missing columns: {missing_cols}")
    
    # Split features and target
    X = train_data[CATEGORICAL_FEATURES + NUMERICAL_FEATURES].copy()
    y = train_data[TARGET].copy()
    
    print(f"\n📊 Dataset Info:")
    print(f"   Features: {len(CATEGORICAL_FEATURES + NUMERICAL_FEATURES)}")
    print(f"   Samples: {len(X)}")
    print(f"   Target range: {y.min():.2f} - {y.max():.2f} tons/ha")
    print(f"   Target mean: {y.mean():.2f} tons/ha")
    
    # Encode categorical features
    print(f"\n🔤 Encoding categorical features...")
    label_encoders = {}
    for col in CATEGORICAL_FEATURES:
        label_encoders[col] = LabelEncoder()
        X[col] = label_encoders[col].fit_transform(X[col].astype(str))
        print(f"   {col}: {len(label_encoders[col].classes_)} classes")
    
    # Handle missing values
    print(f"\n🔧 Handling missing values...")
    missing_before = X.isnull().sum().sum()
    if missing_before > 0:
        print(f"   Found {missing_before} missing values")
        # Fill with median for numerical, mode for categorical
        for col in NUMERICAL_FEATURES:
            if X[col].isnull().any():
                median_val = X[col].median()
                X[col].fillna(median_val, inplace=True)
                print(f"   Filled {col} with median: {median_val:.2f}")
    else:
        print(f"   No missing values found")
    
    # Train model
    print(f"\n🌲 Training Random Forest...")
    print(f"   n_estimators: {args.n_estimators}")
    print(f"   max_depth: {args.max_depth}")
    print(f"   min_samples_split: {args.min_samples_split}")
    print(f"   min_samples_leaf: {args.min_samples_leaf}")
    
    model = RandomForestRegressor(
        n_estimators=args.n_estimators,
        max_depth=args.max_depth,
        min_samples_split=args.min_samples_split,
        min_samples_leaf=args.min_samples_leaf,
        max_features='sqrt',
        random_state=42,
        n_jobs=-1,
        verbose=1
    )
    
    model.fit(X, y)
    
    # Calculate metrics
    print(f"\n📈 Calculating metrics...")
    predictions = model.predict(X)
    r2 = r2_score(y, predictions)
    mape = mean_absolute_percentage_error(y, predictions) * 100
    rmse = np.sqrt(mean_squared_error(y, predictions))
    mae = np.mean(np.abs(y - predictions))
    
    print(f"\n✅ Training Metrics:")
    print(f"   R² Score: {r2:.4f}")
    print(f"   MAPE: {mape:.2f}%")
    print(f"   RMSE: {rmse:.4f} tons/ha")
    print(f"   MAE: {mae:.4f} tons/ha")
    
    # Feature importance
    print(f"\n🎯 Top 10 Feature Importances:")
    feature_names = CATEGORICAL_FEATURES + NUMERICAL_FEATURES
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1][:10]
    for i, idx in enumerate(indices, 1):
        print(f"   {i}. {feature_names[idx]}: {importances[idx]:.4f}")
    
    # Save model
    print(f"\n💾 Saving model artifacts...")
    model_path = os.path.join(args.model_dir, 'model.pkl')
    joblib.dump(model, model_path)
    print(f"   Model: {model_path}")
    
    # Save encoders
    encoders_path = os.path.join(args.model_dir, 'label_encoders.pkl')
    joblib.dump(label_encoders, encoders_path)
    print(f"   Encoders: {encoders_path}")
    
    # Save feature names
    features_path = os.path.join(args.model_dir, 'feature_names.json')
    with open(features_path, 'w') as f:
        json.dump({
            'categorical': CATEGORICAL_FEATURES,
            'numerical': NUMERICAL_FEATURES,
            'all': feature_names
        }, f)
    print(f"   Features: {features_path}")
    
    # Save metadata
    metadata = {
        'model_type': 'RandomForestRegressor',
        'n_estimators': args.n_estimators,
        'max_depth': args.max_depth,
        'feature_names': feature_names,
        'categorical_features': CATEGORICAL_FEATURES,
        'numerical_features': NUMERICAL_FEATURES,
        'target': TARGET,
        'metrics': {
            'r2': float(r2),
            'mape': float(mape),
            'rmse': float(rmse),
            'mae': float(mae)
        },
        'training_samples': len(X),
        'feature_importances': {
            feature_names[i]: float(importances[i])
            for i in range(len(feature_names))
        }
    }
    
    metadata_path = os.path.join(args.model_dir, 'metadata.json')
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"   Metadata: {metadata_path}")
    
    print(f"\n" + "=" * 60)
    print("✅ MODEL TRAINING COMPLETE!")
    print("=" * 60)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--n-estimators', type=int, default=100)
    parser.add_argument('--max-depth', type=int, default=20)
    parser.add_argument('--min-samples-split', type=int, default=10)
    parser.add_argument('--min-samples-leaf', type=int, default=4)
    parser.add_argument('--train', type=str, default=os.environ.get('SM_CHANNEL_TRAIN'))
    parser.add_argument('--model-dir', type=str, default=os.environ.get('SM_MODEL_DIR'))
    
    args = parser.parse_args()
    
    print(f"\nArguments:")
    print(f"  train: {args.train}")
    print(f"  model-dir: {args.model_dir}")
    print(f"  n-estimators: {args.n_estimators}")
    print(f"  max-depth: {args.max_depth}")
    
    train(args)
