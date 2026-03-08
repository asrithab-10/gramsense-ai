"""
Example Usage of SHAP Explainability Engine

This script demonstrates how to use the explainability engine
with the GramSense AI models.

Prerequisites:
    pip install numpy pandas scikit-learn shap tensorflow boto3
"""

import numpy as np
import pandas as pd
from pathlib import Path
import sys

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ml.explainability import ExplainabilityService


def example_1_single_prediction():
    """Example 1: Explain a single yield prediction"""
    print("\n" + "="*80)
    print("EXAMPLE 1: Single Yield Prediction Explanation")
    print("="*80)
    
    # Assume we have a trained yield model
    from sklearn.ensemble import RandomForestRegressor
    
    # Create sample training data
    np.random.seed(42)
    n_samples = 500
    X_train = pd.DataFrame({
        'rainfall_mm': np.random.uniform(400, 1200, n_samples),
        'soil_ph': np.random.uniform(5.5, 8.5, n_samples),
        'temperature_c': np.random.uniform(20, 35, n_samples),
        'fertilizer_kg': np.random.uniform(50, 300, n_samples)
    })
    y_train = (X_train['rainfall_mm'] / 200 + 
               X_train['fertilizer_kg'] / 100 + 
               np.random.normal(0, 0.5, n_samples))
    
    # Train model
    model = RandomForestRegressor(n_estimators=50, random_state=42)
    model.fit(X_train, y_train)
    
    # Initialize explainability service
    service = ExplainabilityService(language='en')
    
    # Initialize model for explainability
    background_data = X_train.sample(100, random_state=42).values
    service.initialize_model(
        model_name='yield',
        model=model,
        background_data=background_data,
        feature_names=X_train.columns.tolist(),
        model_type='tree',
        historical_mape=15.0
    )
    
    # Make a prediction
    test_input = pd.DataFrame({
        'rainfall_mm': [850],
        'soil_ph': [6.5],
        'temperature_c': [28],
        'fertilizer_kg': [150]
    })
    prediction = model.predict(test_input)[0]
    
    # Generate explanation
    explanation = service.explain_prediction(
        model_name='yield',
        prediction_value=prediction,
        input_data=test_input.values,
        feature_values=test_input.iloc[0].to_dict(),
        data_sources=['IMD Weather API', 'Manual Soil Survey'],
        assumptions=['Normal monsoon arrival', 'No pest outbreaks'],
        save_to_s3=False  # Disable S3 for example
    )
    
    # Display results
    print(f"\n📈 Predicted Yield: {prediction:.2f} tons/ha")
    print(f"\n💬 Explanation:")
    print(f"   {explanation['summary']}")
    print(f"\n🎯 Top 3 Factors:")
    for i, factor in enumerate(explanation['top_factors'], 1):
        print(f"   {i}. {factor['factor']}: {factor['importance_pct']:.1f}% ({factor['impact']})")
    print(f"\n📊 Confidence: {explanation['confidence_score']:.1f}% ({explanation['confidence_level']})")
    print(f"\n💡 {explanation['confidence_statement']}")
    
    return service, model, X_train


def example_2_scenario_explanation(service, model, X_train):
    """Example 2: Explain complete scenario with all three models"""
    print("\n" + "="*80)
    print("EXAMPLE 2: Complete Scenario Explanation")
    print("="*80)
    
    # For this example, we'll use the same model for all three predictions
    # In production, you'd have separate yield, water, and income models
    
    # Initialize all three models (using same model for demo)
    background_data = X_train.sample(100, random_state=42).values
    
    service.initialize_model(
        model_name='water',
        model=model,
        background_data=background_data,
        feature_names=X_train.columns.tolist(),
        model_type='tree',
        historical_mape=18.0
    )
    
    service.initialize_model(
        model_name='income',
        model=model,
        background_data=background_data,
        feature_names=X_train.columns.tolist(),
        model_type='tree',
        historical_mape=20.0
    )
    
    # Test input
    test_input = X_train.iloc[0:1].values
    test_features = X_train.iloc[0].to_dict()
    
    # Generate scenario explanation
    scenario_explanation = service.explain_scenario(
        scenario_id='demo_scenario_001',
        yield_prediction={
            'prediction_value': model.predict(test_input)[0],
            'input_data': test_input,
            'feature_values': test_features,
            'data_sources': ['IMD Weather', 'Soil Survey']
        },
        water_prediction={
            'prediction_value': model.predict(test_input)[0] * 2,  # Mock water
            'input_data': test_input,
            'feature_values': test_features,
            'data_sources': ['IMD Weather', 'FAO Database']
        },
        income_prediction={
            'prediction_value': model.predict(test_input)[0] * 10,  # Mock income
            'input_data': test_input,
            'feature_values': test_features,
            'data_sources': ['AGMARKNET', 'Yield Prediction']
        },
        save_to_s3=False
    )
    
    # Display results
    print(f"\n📋 Scenario ID: {scenario_explanation['scenario_id']}")
    print(f"\n📊 Overall Confidence: {scenario_explanation['overall_confidence']['score']:.1f}%")
    print(f"   Level: {scenario_explanation['overall_confidence']['level']}")
    
    print(f"\n💡 Key Insights:")
    for insight in scenario_explanation['key_insights']:
        print(f"   - {insight}")
    
    print(f"\n📈 Individual Predictions:")
    for model_name, exp in scenario_explanation['explanations'].items():
        print(f"\n   {model_name.upper()}:")
        print(f"   Value: {exp['prediction_value']:.2f}")
        print(f"   Confidence: {exp['confidence_score']:.1f}%")
        print(f"   Top factor: {exp['top_factors'][0]['factor']} ({exp['top_factors'][0]['importance_pct']:.1f}%)")


def example_3_confidence_scenarios():
    """Example 3: Different confidence scenarios"""
    print("\n" + "="*80)
    print("EXAMPLE 3: Confidence Scenarios")
    print("="*80)
    
    from ml.explainability.confidence_calculator import ConfidenceCalculator
    
    calculator = ConfidenceCalculator()
    
    scenarios = [
        {
            'name': 'High Confidence',
            'ensemble_preds': [5.0, 5.1, 4.9, 5.2, 5.0],
            'data_freshness': {'weather': 1, 'soil': 3},
            'data_completeness': 1.0
        },
        {
            'name': 'Moderate Confidence',
            'ensemble_preds': [4.5, 5.5, 5.0, 5.3, 4.8],
            'data_freshness': {'weather': 10, 'soil': 30},
            'data_completeness': 0.9
        },
        {
            'name': 'Low Confidence',
            'ensemble_preds': [3.0, 5.5, 4.0, 6.2, 3.8],
            'data_freshness': {'weather': 45, 'soil': 90},
            'data_completeness': 0.7
        }
    ]
    
    for scenario in scenarios:
        print(f"\n📊 {scenario['name']}:")
        confidence = calculator.calculate_confidence(
            model_name='yield',
            ensemble_predictions=scenario['ensemble_preds'],
            data_freshness_days=scenario['data_freshness'],
            data_completeness=scenario['data_completeness']
        )
        
        print(f"   Predictions: {scenario['ensemble_preds']}")
        print(f"   Confidence: {confidence['confidence_score']:.1f}% ({confidence['confidence_level']})")
        print(f"   Model confidence: {confidence['model_confidence']:.1f}%")
        print(f"   Data confidence: {confidence['data_confidence']:.1f}%")
        
        if confidence['uncertainty_sources']:
            print(f"   Uncertainty sources:")
            for source in confidence['uncertainty_sources']:
                print(f"      - {source}")
        
        # Get recommendation
        rec = calculator.get_confidence_threshold_recommendation(
            confidence['confidence_score']
        )
        print(f"   Recommendation: {rec['message']}")


def example_4_api_integration():
    """Example 4: API endpoint integration pattern"""
    print("\n" + "="*80)
    print("EXAMPLE 4: API Integration Pattern")
    print("="*80)
    
    print("""
    # FastAPI endpoint example
    
    from fastapi import APIRouter, HTTPException
    from ml.explainability import ExplainabilityService
    
    router = APIRouter()
    explainability_service = ExplainabilityService(
        s3_bucket='gramsense-explainability'
    )
    
    @router.post("/api/v1/scenarios/{scenario_id}/simulate")
    async def simulate_scenario(
        scenario_id: str,
        request: ScenarioRequest
    ):
        try:
            # 1. Run ML predictions
            predictions = await run_predictions(request)
            
            # 2. Generate explanations
            explanations = explainability_service.explain_scenario(
                scenario_id=scenario_id,
                yield_prediction={
                    'prediction_value': predictions['yield']['value'],
                    'input_data': predictions['yield']['features'],
                    'feature_values': predictions['yield']['feature_dict'],
                    'ensemble_predictions': predictions['yield']['ensemble'],
                    'data_sources': ['IMD Weather', 'Soil Survey'],
                    'assumptions': ['Normal monsoon']
                },
                water_prediction={...},
                income_prediction={...}
            )
            
            # 3. Return combined response
            return {
                'scenario_id': scenario_id,
                'predictions': predictions,
                'explanations': explanations,
                'overall_confidence': explanations['overall_confidence']
            }
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    # Frontend usage
    const response = await fetch(`/api/v1/scenarios/${scenarioId}/simulate`, {
        method: 'POST',
        body: JSON.stringify(scenarioData)
    });
    
    const result = await response.json();
    
    // Display explanation
    document.getElementById('summary').textContent = 
        result.explanations.yield.summary;
    
    // Display top factors
    result.explanations.yield.top_factors.forEach((factor, i) => {
        console.log(`${i+1}. ${factor.factor}: ${factor.importance_pct}%`);
    });
    
    // Display confidence badge
    const confidenceLevel = result.explanations.yield.confidence_level;
    document.getElementById('confidence-badge').className = 
        `badge badge-${confidenceLevel}`;
    """)


def main():
    """Run all examples"""
    print("\n" + "="*80)
    print("SHAP EXPLAINABILITY ENGINE - USAGE EXAMPLES")
    print("="*80)
    
    try:
        # Example 1: Single prediction
        service, model, X_train = example_1_single_prediction()
        
        # Example 2: Scenario explanation
        example_2_scenario_explanation(service, model, X_train)
        
        # Example 3: Confidence scenarios
        example_3_confidence_scenarios()
        
        # Example 4: API integration
        example_4_api_integration()
        
        print("\n" + "="*80)
        print("✅ ALL EXAMPLES COMPLETED SUCCESSFULLY")
        print("="*80)
        print("\nThe explainability engine is ready for integration!")
        print("\nNext steps:")
        print("  1. Integrate with scenario simulation workflow (Task 5.2)")
        print("  2. Add to Step Functions state machine")
        print("  3. Create Lambda function for SHAP calculation")
        print("  4. Configure S3 bucket for audit trail")
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
