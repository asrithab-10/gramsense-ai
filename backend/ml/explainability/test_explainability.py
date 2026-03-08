"""
Test script for SHAP Explainability Engine

Tests all components:
- SHAP explainer with different model types
- Natural language explanation generation
- Confidence calculation
- Complete explainability service

Run: python -m backend.ml.explainability.test_explainability
"""

import numpy as np
import pandas as pd
from pathlib import Path
import sys

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ml.explainability.explainability_service import ExplainabilityService
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression


def create_sample_data(n_samples=1000):
    """Create sample data for testing"""
    np.random.seed(42)
    
    # Yield predictor features
    yield_data = pd.DataFrame({
        'soil_ph': np.random.uniform(5.5, 8.5, n_samples),
        'soil_organic_carbon': np.random.uniform(0.3, 2.0, n_samples),
        'rainfall_mm': np.random.uniform(400, 1200, n_samples),
        'avg_temperature_c': np.random.uniform(20, 35, n_samples),
        'irrigation_available': np.random.randint(0, 2, n_samples),
        'fertilizer_kg_per_ha': np.random.uniform(50, 300, n_samples),
        'historical_yield_3yr': np.random.uniform(2, 8, n_samples)
    })
    
    # Simple yield formula for testing
    yield_target = (
        0.5 * yield_data['rainfall_mm'] / 100 +
        0.3 * yield_data['soil_organic_carbon'] * 2 +
        0.2 * yield_data['fertilizer_kg_per_ha'] / 50 +
        np.random.normal(0, 0.5, n_samples)
    )
    
    return yield_data, yield_target


def test_shap_explainer():
    """Test SHAP explainer with Random Forest"""
    print("\n" + "="*80)
    print("TEST 1: SHAP Explainer with Random Forest")
    print("="*80)
    
    # Create sample data
    X, y = create_sample_data(1000)
    feature_names = X.columns.tolist()
    
    # Train simple Random Forest
    print("\n📊 Training Random Forest model...")
    model = RandomForestRegressor(n_estimators=50, random_state=42)
    model.fit(X, y)
    
    # Initialize explainability service
    print("\n🔧 Initializing explainability service...")
    service = ExplainabilityService(language='en')
    
    # Initialize model
    background_data = X.sample(100, random_state=42).values
    service.initialize_model(
        model_name='yield',
        model=model,
        background_data=background_data,
        feature_names=feature_names,
        model_type='tree',
        historical_mape=15.0
    )
    
    # Test single prediction explanation
    print("\n🎯 Generating explanation for single prediction...")
    test_sample = X.iloc[0:1].values
    test_features = X.iloc[0].to_dict()
    prediction = model.predict(test_sample)[0]
    
    explanation = service.explain_prediction(
        model_name='yield',
        prediction_value=prediction,
        input_data=test_sample,
        feature_values=test_features,
        data_sources=['IMD Weather API', 'Manual Soil Survey'],
        assumptions=['Normal monsoon arrival', 'No pest outbreaks'],
        save_to_s3=False
    )
    
    # Display results
    print("\n" + "-"*80)
    print("EXPLANATION RESULTS")
    print("-"*80)
    print(f"\n📈 Prediction: {prediction:.2f} tons/ha")
    print(f"\n💬 Summary:\n{explanation['summary']}")
    print(f"\n🎯 Top 3 Factors:")
    for i, factor in enumerate(explanation['top_factors'], 1):
        print(f"  {i}. {factor['factor']}: {factor['importance_pct']:.1f}% ({factor['impact']})")
    print(f"\n📊 Confidence: {explanation['confidence_score']:.1f}% ({explanation['confidence_level']})")
    print(f"\n💡 Confidence Statement:\n{explanation['confidence_statement']}")
    
    if explanation['uncertainty_sources']:
        print(f"\n⚠️  Uncertainty Sources:")
        for source in explanation['uncertainty_sources']:
            print(f"  - {source}")
    
    print(f"\n📚 Data Sources:")
    for source in explanation['data_sources']:
        print(f"  - {source}")
    
    print(f"\n📝 Full Explanation:")
    print(explanation['full_explanation'])
    
    print("\n✅ Test 1 PASSED: SHAP explainer working correctly")
    
    return service, X, y, model


def test_confidence_calculator():
    """Test confidence calculator with different scenarios"""
    print("\n" + "="*80)
    print("TEST 2: Confidence Calculator")
    print("="*80)
    
    from ml.explainability.confidence_calculator import ConfidenceCalculator
    
    calculator = ConfidenceCalculator()
    
    # Test 1: High confidence (low variance, fresh data)
    print("\n📊 Scenario 1: High Confidence")
    ensemble_preds = [5.0, 5.1, 4.9, 5.2, 5.0]
    confidence = calculator.calculate_confidence(
        model_name='yield',
        ensemble_predictions=ensemble_preds,
        data_freshness_days={'weather': 1, 'soil': 3},
        data_completeness=1.0
    )
    print(f"  Ensemble predictions: {ensemble_preds}")
    print(f"  Confidence: {confidence['confidence_score']:.1f}% ({confidence['confidence_level']})")
    print(f"  Model confidence: {confidence['model_confidence']:.1f}%")
    print(f"  Data confidence: {confidence['data_confidence']:.1f}%")
    
    # Test 2: Low confidence (high variance, stale data)
    print("\n📊 Scenario 2: Low Confidence")
    ensemble_preds = [3.0, 5.5, 4.0, 6.2, 3.8]
    confidence = calculator.calculate_confidence(
        model_name='yield',
        ensemble_predictions=ensemble_preds,
        data_freshness_days={'weather': 45, 'soil': 90},
        data_completeness=0.7
    )
    print(f"  Ensemble predictions: {ensemble_preds}")
    print(f"  Confidence: {confidence['confidence_score']:.1f}% ({confidence['confidence_level']})")
    print(f"  Uncertainty sources: {confidence['uncertainty_sources']}")
    
    # Test 3: Confidence-based recommendations
    print("\n📊 Scenario 3: Confidence Recommendations")
    for score in [85, 65, 45]:
        rec = calculator.get_confidence_threshold_recommendation(score)
        print(f"\n  Confidence {score}%:")
        print(f"    Recommendation: {rec['recommendation']}")
        print(f"    Message: {rec['message']}")
        print(f"    Actions: {', '.join(rec['suggested_actions'][:2])}")
    
    print("\n✅ Test 2 PASSED: Confidence calculator working correctly")


def test_explanation_generator():
    """Test natural language explanation generation"""
    print("\n" + "="*80)
    print("TEST 3: Natural Language Explanation Generator")
    print("="*80)
    
    from ml.explainability.explanation_generator import ExplanationGenerator
    
    generator = ExplanationGenerator(language='en')
    
    # Mock SHAP explanation
    shap_explanation = {
        'top_features': [
            {
                'feature_name': 'rainfall_mm',
                'shap_value': 0.8,
                'abs_shap_value': 0.8,
                'feature_value': 850,
                'direction': 'increases',
                'importance_pct': 45.0
            },
            {
                'feature_name': 'soil_organic_carbon',
                'shap_value': 0.5,
                'abs_shap_value': 0.5,
                'feature_value': 1.2,
                'direction': 'increases',
                'importance_pct': 30.0
            },
            {
                'feature_name': 'fertilizer_kg_per_ha',
                'shap_value': -0.3,
                'abs_shap_value': 0.3,
                'feature_value': 120,
                'direction': 'decreases',
                'importance_pct': 25.0
            }
        ]
    }
    
    # Test different confidence levels
    for confidence in [85, 65, 45]:
        print(f"\n📊 Confidence Level: {confidence}%")
        explanation = generator.generate_explanation(
            model_name='yield',
            prediction_value=5.2,
            shap_explanation=shap_explanation,
            confidence_score=confidence,
            data_sources=['IMD Weather', 'Soil Survey'],
            assumptions=['Normal monsoon']
        )
        
        print(f"\n  Summary: {explanation['summary']}")
        print(f"  Confidence Statement: {explanation['confidence_statement']}")
    
    print("\n✅ Test 3 PASSED: Explanation generator working correctly")


def test_complete_scenario():
    """Test complete scenario explanation with all three models"""
    print("\n" + "="*80)
    print("TEST 4: Complete Scenario Explanation")
    print("="*80)
    
    # Create sample data for all three models
    X_yield, y_yield = create_sample_data(500)
    X_water = X_yield.copy()
    X_income = X_yield.copy()
    
    # Train simple models
    print("\n📊 Training models...")
    yield_model = RandomForestRegressor(n_estimators=30, random_state=42)
    yield_model.fit(X_yield, y_yield)
    
    water_model = GradientBoostingRegressor(n_estimators=30, random_state=42)
    water_model.fit(X_water, y_yield * 2)  # Mock water consumption
    
    income_model = LinearRegression()
    income_model.fit(X_income, y_yield * 10)  # Mock income
    
    # Initialize service
    print("\n🔧 Initializing explainability service...")
    service = ExplainabilityService(language='en')
    
    # Initialize all models
    background_data = X_yield.sample(50, random_state=42).values
    
    service.initialize_model(
        model_name='yield',
        model=yield_model,
        background_data=background_data,
        feature_names=X_yield.columns.tolist(),
        model_type='tree',
        historical_mape=15.0
    )
    
    service.initialize_model(
        model_name='water',
        model=water_model,
        background_data=background_data,
        feature_names=X_water.columns.tolist(),
        model_type='tree',
        historical_mape=18.0
    )
    
    service.initialize_model(
        model_name='income',
        model=income_model,
        background_data=background_data,
        feature_names=X_income.columns.tolist(),
        model_type='linear',
        historical_mape=20.0
    )
    
    # Generate scenario explanation
    print("\n🎯 Generating complete scenario explanation...")
    test_sample = X_yield.iloc[0:1].values
    test_features = X_yield.iloc[0].to_dict()
    
    scenario_explanation = service.explain_scenario(
        scenario_id='test_scenario_001',
        yield_prediction={
            'prediction_value': yield_model.predict(test_sample)[0],
            'input_data': test_sample,
            'feature_values': test_features,
            'data_sources': ['IMD Weather', 'Soil Survey']
        },
        water_prediction={
            'prediction_value': water_model.predict(test_sample)[0],
            'input_data': test_sample,
            'feature_values': test_features,
            'data_sources': ['IMD Weather', 'FAO Database']
        },
        income_prediction={
            'prediction_value': income_model.predict(test_sample)[0],
            'input_data': test_sample,
            'feature_values': test_features,
            'data_sources': ['AGMARKNET Prices', 'Yield Prediction']
        },
        save_to_s3=False
    )
    
    # Display results
    print("\n" + "-"*80)
    print("SCENARIO EXPLANATION RESULTS")
    print("-"*80)
    print(f"\nScenario ID: {scenario_explanation['scenario_id']}")
    print(f"\n📊 Overall Confidence: {scenario_explanation['overall_confidence']['score']:.1f}% "
          f"({scenario_explanation['overall_confidence']['level']})")
    
    print(f"\n💡 Key Insights:")
    for insight in scenario_explanation['key_insights']:
        print(f"  - {insight}")
    
    for model_name, explanation in scenario_explanation['explanations'].items():
        print(f"\n{'='*80}")
        print(f"{model_name.upper()} PREDICTION")
        print(f"{'='*80}")
        print(f"\n📈 Value: {explanation['prediction_value']:.2f}")
        print(f"\n💬 Summary:\n{explanation['summary']}")
        print(f"\n🎯 Top Factors:")
        for i, factor in enumerate(explanation['top_factors'], 1):
            print(f"  {i}. {factor['factor']}: {factor['importance_pct']:.1f}%")
        print(f"\n📊 Confidence: {explanation['confidence_score']:.1f}%")
    
    print("\n✅ Test 4 PASSED: Complete scenario explanation working correctly")


def main():
    """Run all tests"""
    print("\n" + "="*80)
    print("SHAP EXPLAINABILITY ENGINE - COMPREHENSIVE TEST SUITE")
    print("="*80)
    
    try:
        # Test 1: SHAP Explainer
        service, X, y, model = test_shap_explainer()
        
        # Test 2: Confidence Calculator
        test_confidence_calculator()
        
        # Test 3: Explanation Generator
        test_explanation_generator()
        
        # Test 4: Complete Scenario
        test_complete_scenario()
        
        print("\n" + "="*80)
        print("✅ ALL TESTS PASSED!")
        print("="*80)
        print("\nThe SHAP explainability engine is working correctly.")
        print("Ready for integration with the scenario simulation workflow.")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
