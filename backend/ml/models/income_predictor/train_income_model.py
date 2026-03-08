"""
Train Income Predictor Model
- Load income_training_data.csv
- Train/val/test split
- Train XGBoost model
- Evaluate accuracy
- Save model
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import xgboost as xgb
import joblib
import os
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - TRAIN INCOME PREDICTOR")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
DATA_DIR = 'backend/ml/data/processed'
MODEL_DIR = 'backend/ml/models/income_predictor'
os.makedirs(MODEL_DIR, exist_ok=True)

# ============================================================================
# STEP 1: LOAD DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING DATA")
print("=" * 80)

df = pd.read_csv(f'{DATA_DIR}/income_training_data.csv')
print(f"✅ Loaded income_training_data.csv: {len(df)} records")
print(f"   Columns: {list(df.columns)}")

# ============================================================================
# STEP 2: PREPARE FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: PREPARING FEATURES")
print("=" * 80)

# Separate features and target
target_col = 'gross_income_lakhs_inr'
categorical_cols = ['crop_type', 'crop_stability']
id_cols = ['district', 'state', 'year']

# Encode categorical variables
label_encoders = {}
for col in categorical_cols:
    if col in df.columns:
        le = LabelEncoder()
        df[f'{col}_encoded'] = le.fit_transform(df[col])
        label_encoders[col] = le
        print(f"✅ Encoded {col}: {len(le.classes_)} classes")

# Select feature columns (exclude target, IDs, and original categorical)
feature_cols = [col for col in df.columns 
                if col not in [target_col] + id_cols + categorical_cols]

print(f"\n✅ Selected {len(feature_cols)} features:")
for col in feature_cols:
    print(f"   - {col}")

X = df[feature_cols].values
y = df[target_col].values

print(f"\n✅ Feature matrix shape: {X.shape}")
print(f"✅ Target vector shape: {y.shape}")

# ============================================================================
# STEP 3: TRAIN/VAL/TEST SPLIT
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: TRAIN/VAL/TEST SPLIT")
print("=" * 80)

# Split: 70% train, 15% val, 15% test
X_temp, X_test, y_temp, y_test = train_test_split(
    X, y, test_size=0.15, random_state=42
)

X_train, X_val, y_train, y_val = train_test_split(
    X_temp, y_temp, test_size=0.176, random_state=42  # 0.176 * 0.85 ≈ 0.15
)

print(f"✅ Train set: {len(X_train)} samples ({len(X_train)/len(X)*100:.1f}%)")
print(f"✅ Val set: {len(X_val)} samples ({len(X_val)/len(X)*100:.1f}%)")
print(f"✅ Test set: {len(X_test)} samples ({len(X_test)/len(X)*100:.1f}%)")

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
    # MAPE with handling for negative values
    mape = np.mean(np.abs((y_true - y_pred) / (np.abs(y_true) + 1e-10))) * 100
    
    print(f"\n{set_name} Set Metrics:")
    print(f"  MAE:  ₹{mae:.4f} lakhs/ha (₹{mae*100000:.2f}/ha)")
    print(f"  RMSE: ₹{rmse:.4f} lakhs/ha (₹{rmse*100000:.2f}/ha)")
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
model_path = f'{MODEL_DIR}/income_model.joblib'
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
print(f"  Test MAE: ₹{test_metrics['mae']:.4f} lakhs/ha (₹{test_metrics['mae']*100000:.2f}/ha)")
print(f"  Test MAPE: {test_metrics['mape']:.2f}%")
print(f"\nModel saved to: {MODEL_DIR}/")
print("=" * 80)
