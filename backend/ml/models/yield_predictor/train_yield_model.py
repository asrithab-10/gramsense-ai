"""
Train Yield Predictor Model
- Load training_dataset_full.csv (or train/val/test splits)
- Train XGBoost model
- Evaluate accuracy
- Save model
"""
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import xgboost as xgb
import joblib
import os
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - TRAIN YIELD PREDICTOR")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
DATA_DIR = 'backend/ml/data/processed'
MODEL_DIR = 'backend/ml/models/yield_predictor'
os.makedirs(MODEL_DIR, exist_ok=True)

# ============================================================================
# STEP 1: LOAD DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING DATA")
print("=" * 80)

# Check if split files exist
if os.path.exists(f'{DATA_DIR}/training_dataset_train.csv'):
    print("Loading pre-split datasets...")
    train_df = pd.read_csv(f'{DATA_DIR}/training_dataset_train.csv')
    val_df = pd.read_csv(f'{DATA_DIR}/training_dataset_val.csv')
    test_df = pd.read_csv(f'{DATA_DIR}/training_dataset_test.csv')
    
    print(f"✅ Train set: {len(train_df)} records")
    print(f"✅ Val set: {len(val_df)} records")
    print(f"✅ Test set: {len(test_df)} records")
    
    # Combine for encoding
    df = pd.concat([train_df, val_df, test_df], ignore_index=True)
else:
    print("Loading full dataset...")
    df = pd.read_csv(f'{DATA_DIR}/training_dataset_full.csv')
    print(f"✅ Loaded training_dataset_full.csv: {len(df)} records")
    train_df = val_df = test_df = None

print(f"   Columns: {list(df.columns)}")

# ============================================================================
# STEP 2: PREPARE FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: PREPARING FEATURES")
print("=" * 80)

# Identify target and feature columns
target_col = 'yield_tons_per_ha'
id_cols = ['district', 'year', 'State Name']
categorical_cols = ['crop_type', 'season']

# Check which columns exist
if 'crop_type' not in df.columns and 'crop' in df.columns:
    categorical_cols = ['crop']
    print("⚠️ Using 'crop' instead of 'crop_type'")

# Encode categorical variables
label_encoders = {}
for col in categorical_cols:
    if col in df.columns:
        le = LabelEncoder()
        df[f'{col}_encoded'] = le.fit_transform(df[col])
        label_encoders[col] = le
        print(f"✅ Encoded {col}: {len(le.classes_)} classes")

# Select feature columns
exclude_cols = [target_col, 'yield_kg_per_ha', 'production_1000_tons'] + id_cols + categorical_cols
if 'split' in df.columns:
    exclude_cols.append('split')

feature_cols = [col for col in df.columns if col not in exclude_cols]

print(f"\n✅ Selected {len(feature_cols)} features:")
for col in feature_cols:
    print(f"   - {col}")

# ============================================================================
# STEP 3: PREPARE TRAIN/VAL/TEST SETS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: PREPARING TRAIN/VAL/TEST SETS")
print("=" * 80)

if train_df is not None:
    # Use pre-split data
    # Apply encoding to each split
    for split_df in [train_df, val_df, test_df]:
        for col in categorical_cols:
            if col in split_df.columns:
                split_df[f'{col}_encoded'] = label_encoders[col].transform(split_df[col])
    
    X_train = train_df[feature_cols].values
    y_train = train_df[target_col].values
    
    X_val = val_df[feature_cols].values
    y_val = val_df[target_col].values
    
    X_test = test_df[feature_cols].values
    y_test = test_df[target_col].values
else:
    # Use split column if available
    if 'split' in df.columns:
        train_df = df[df['split'] == 'train']
        val_df = df[df['split'] == 'val']
        test_df = df[df['split'] == 'test']
        
        X_train = train_df[feature_cols].values
        y_train = train_df[target_col].values
        
        X_val = val_df[feature_cols].values
        y_val = val_df[target_col].values
        
        X_test = test_df[feature_cols].values
        y_test = test_df[target_col].values
    else:
        # Manual split
        from sklearn.model_selection import train_test_split
        
        X = df[feature_cols].values
        y = df[target_col].values
        
        X_temp, X_test, y_temp, y_test = train_test_split(
            X, y, test_size=0.15, random_state=42
        )
        
        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp, test_size=0.176, random_state=42
        )

print(f"✅ Train set: {len(X_train)} samples ({len(X_train)/(len(X_train)+len(X_val)+len(X_test))*100:.1f}%)")
print(f"✅ Val set: {len(X_val)} samples ({len(X_val)/(len(X_train)+len(X_val)+len(X_test))*100:.1f}%)")
print(f"✅ Test set: {len(X_test)} samples ({len(X_test)/(len(X_train)+len(X_val)+len(X_test))*100:.1f}%)")

# ============================================================================
# STEP 4: TRAIN MODEL
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: TRAINING XGBOOST MODEL")
print("=" * 80)

# XGBoost parameters
params = {
    'objective': 'reg:squarederror',
    'max_depth': 6,
    'learning_rate': 0.1,
    'n_estimators': 200,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'random_state': 42,
    'n_jobs': -1
}

print(f"Model parameters:")
for key, value in params.items():
    print(f"  {key}: {value}")

# Train model
model = xgb.XGBRegressor(**params)
model.fit(
    X_train, y_train,
    eval_set=[(X_train, y_train), (X_val, y_val)],
    verbose=False
)

print(f"✅ Model trained successfully")

# ============================================================================
# STEP 5: EVALUATE MODEL
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: EVALUATING MODEL")
print("=" * 80)

# Predictions
y_train_pred = model.predict(X_train)
y_val_pred = model.predict(X_val)
y_test_pred = model.predict(X_test)

# Metrics
def calculate_metrics(y_true, y_pred, set_name):
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    mape = np.mean(np.abs((y_true - y_pred) / (y_true + 1e-10))) * 100
    
    print(f"\n{set_name} Set Metrics:")
    print(f"  MAE:  {mae:.4f} tons/ha")
    print(f"  RMSE: {rmse:.4f} tons/ha")
    print(f"  R²:   {r2:.4f}")
    print(f"  MAPE: {mape:.2f}%")
    
    return {'mae': mae, 'rmse': rmse, 'r2': r2, 'mape': mape}

train_metrics = calculate_metrics(y_train, y_train_pred, "Train")
val_metrics = calculate_metrics(y_val, y_val_pred, "Validation")
test_metrics = calculate_metrics(y_test, y_test_pred, "Test")

# Feature importance
print("\n" + "=" * 80)
print("FEATURE IMPORTANCE (Top 10)")
print("=" * 80)

feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False)

print(feature_importance.head(10).to_string(index=False))

# ============================================================================
# STEP 6: SAVE MODEL
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: SAVING MODEL")
print("=" * 80)

# Save model
model_path = f'{MODEL_DIR}/yield_model.joblib'
joblib.dump(model, model_path)
print(f"✅ Saved model: {model_path}")

# Save label encoders
encoders_path = f'{MODEL_DIR}/label_encoders.joblib'
joblib.dump(label_encoders, encoders_path)
print(f"✅ Saved label encoders: {encoders_path}")

# Save feature names
feature_names_path = f'{MODEL_DIR}/feature_names.joblib'
joblib.dump(feature_cols, feature_names_path)
print(f"✅ Saved feature names: {feature_names_path}")

# Save metrics
metrics = {
    'train': train_metrics,
    'val': val_metrics,
    'test': test_metrics,
    'feature_importance': feature_importance.to_dict('records')
}
metrics_path = f'{MODEL_DIR}/metrics.joblib'
joblib.dump(metrics, metrics_path)
print(f"✅ Saved metrics: {metrics_path}")

# ============================================================================
# STEP 7: SUMMARY
# ============================================================================

print("\n" + "=" * 80)
print("TRAINING COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"\nModel Performance:")
print(f"  Test R²: {test_metrics['r2']:.4f}")
print(f"  Test MAE: {test_metrics['mae']:.4f} tons/ha")
print(f"  Test MAPE: {test_metrics['mape']:.2f}%")
print(f"\nModel saved to: {MODEL_DIR}/")
print("=" * 80)
