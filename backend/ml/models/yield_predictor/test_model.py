"""
Test script for Random Forest Yield Predictor

Quick test to verify model training and prediction pipeline.
"""

import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(backend_dir))

import numpy as np
import pandas as pd
from train_local import YieldPredictor, CATEGORICAL_FEATURES, NUMERICAL_FEATURES


def test_model_training():
    """Test model training with small dataset"""
    print("\n" + "="*80)
    print("Testing Random Forest Yield Predictor")
    print("="*80)
    
    # Create small test dataset
    print("\n1. Creating test dataset...")
    n_samples = 1000
    
    test_data = {
        'crop_type': np.random.choice(['rice', 'wheat', 'maize'], n_samples),
        'season': np.random.choice(['kharif', 'rabi'], n_samples),
        'soil_ph': np.random.normal(6.5, 0.5, n_samples),
        'soil_organic_carbon': np.random.gamma(2, 0.3, n_samples),
        'soil_sand': np.random.uniform(20, 60, n_samples),
        'soil_silt': np.random.uniform(20, 60, n_samples),
        'soil_clay': np.random.uniform(10, 40, n_samples),
        'rainfall_mm': np.random.gamma(4, 150, n_samples),
        'avg_temperature_c': np.random.normal(25, 3, n_samples),
        'rainfall_cv': np.random.beta(2, 5, n_samples),
        'irrigation_available': np.random.choice([0, 1], n_samples),
        'fertilizer_kg_per_ha': np.random.gamma(3, 30, n_samples),
        'historical_yield_3yr': np.random.normal(4.0, 1.0, n_samples),
        'planting_day_of_year': np.random.randint(150, 210, n_samples),
        'yield_tons_per_ha': np.random.normal(4.0, 1.5, n_samples).clip(0.5, 10)
    }
    
    df = pd.DataFrame(test_data)
    print(f"   Created {len(df)} samples")
    
    # Split data
    print("\n2. Splitting data...")
    train_size = int(0.8 * len(df))
    train_df = df[:train_size]
    test_df = df[train_size:]
    
    X_train = train_df[CATEGORICAL_FEATURES + NUMERICAL_FEATURES]
    y_train = train_df['yield_tons_per_ha']
    X_test = test_df[CATEGORICAL_FEATURES + NUMERICAL_FEATURES]
    y_test = test_df['yield_tons_per_ha']
    
    print(f"   Training: {len(X_train)} samples")
    print(f"   Test: {len(X_test)} samples")
    
    # Train model
    print("\n3. Training model...")
    predictor = YieldPredictor(n_estimators=50, random_state=42)
    
    X_train_processed = predictor.preprocess_features(X_train, fit=True)
    X_test_processed = predictor.preprocess_features(X_test, fit=False)
    
    predictor.train(X_train_processed, y_train, X_test_processed, y_test)
    
    # Get feature importance
    print("\n4. Feature importance...")
    predictor.get_feature_importance(top_n=10)
    
    # Make predictions
    print("\n5. Making predictions...")
    predictions = predictor.predict(X_test_processed)
    
    print(f"\n   Sample predictions:")
    for i in range(min(5, len(predictions))):
        print(f"   Actual: {y_test.iloc[i]:.2f}, Predicted: {predictions[i]:.2f}")
    
    # Test single prediction
    print("\n6. Testing single prediction...")
    sample = X_test.iloc[0:1]
    sample_processed = predictor.preprocess_features(sample, fit=False)
    single_pred = predictor.predict(sample_processed)
    
    print(f"   Input features:")
    for col in sample.columns:
        print(f"     {col}: {sample[col].values[0]}")
    print(f"   Predicted yield: {single_pred[0]:.2f} tons/ha")
    
    print("\n" + "="*80)
    print("✅ All tests passed!")
    print("="*80)
    
    return predictor


def test_prediction_api_format():
    """Test prediction in API format"""
    print("\n" + "="*80)
    print("Testing API Prediction Format")
    print("="*80)
    
    # Simulate API input
    api_input = {
        'crop_type': 'rice',
        'season': 'kharif',
        'soil_properties': {
            'ph': 6.5,
            'organic_carbon': 0.8,
            'sand': 40,
            'silt': 40,
            'clay': 20
        },
        'weather_data': {
            'rainfall_mm': 800,
            'avg_temperature_c': 28,
            'rainfall_cv': 0.3
        },
        'management': {
            'irrigation_available': True,
            'fertilizer_kg_per_ha': 120
        },
        'historical_yield': 4.0,
        'planting_day': 165
    }
    
    print("\n📥 API Input:")
    print(f"   Crop: {api_input['crop_type']}")
    print(f"   Season: {api_input['season']}")
    print(f"   Soil pH: {api_input['soil_properties']['ph']}")
    print(f"   Rainfall: {api_input['weather_data']['rainfall_mm']} mm")
    print(f"   Temperature: {api_input['weather_data']['avg_temperature_c']}°C")
    print(f"   Irrigation: {api_input['management']['irrigation_available']}")
    
    # Convert to model format
    model_input = pd.DataFrame([{
        'crop_type': api_input['crop_type'],
        'season': api_input['season'],
        'soil_ph': api_input['soil_properties']['ph'],
        'soil_organic_carbon': api_input['soil_properties']['organic_carbon'],
        'soil_sand': api_input['soil_properties']['sand'],
        'soil_silt': api_input['soil_properties']['silt'],
        'soil_clay': api_input['soil_properties']['clay'],
        'rainfall_mm': api_input['weather_data']['rainfall_mm'],
        'avg_temperature_c': api_input['weather_data']['avg_temperature_c'],
        'rainfall_cv': api_input['weather_data']['rainfall_cv'],
        'irrigation_available': int(api_input['management']['irrigation_available']),
        'fertilizer_kg_per_ha': api_input['management']['fertilizer_kg_per_ha'],
        'historical_yield_3yr': api_input['historical_yield'],
        'planting_day_of_year': api_input['planting_day']
    }])
    
    print("\n✅ Successfully converted API input to model format")
    print(f"   Model input shape: {model_input.shape}")
    
    print("\n" + "="*80)
    print("✅ API format test passed!")
    print("="*80)


if __name__ == '__main__':
    # Run tests
    predictor = test_model_training()
    test_prediction_api_format()
    
    print("\n🎉 All tests completed successfully!")
    print("\nNext steps:")
    print("  1. Generate full training dataset:")
    print("     python ml/data/synthetic/generate_yield_data.py --samples 50000")
    print("  2. Train production model:")
    print("     python ml/models/yield_predictor/train_local.py")
    print("  3. Deploy to SageMaker:")
    print("     python ml/models/yield_predictor/train_sagemaker.py")
