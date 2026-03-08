# SHAP Explainability Engine

Complete explainability system for GramSense AI predictions using SHAP (SHapley Additive exPlanations).

## Overview

The explainability engine provides:
- **SHAP-based feature importance** - Identifies top 3 factors influencing each prediction
- **Natural language explanations** - Simple, jargon-free explanations in English (MVP)
- **Confidence scores** - Calculated from ensemble variance and data quality
- **Audit trail** - Stores all explanations in S3 for accountability

## Components

### 1. SHAPExplainer (`shap_explainer.py`)
Core SHAP calculation engine that works with all three ML models:
- Random Forest (yield predictor)
- Physics-informed NN (water consumption)
- Ensemble model (income predictor)

**Key Features:**
- Supports multiple model types (tree, deep, linear, kernel)
- Extracts top 3 features by absolute SHAP value
- Calculates feature importance percentages
- Batch processing support

### 2. ExplanationGenerator (`explanation_generator.py`)
Converts SHAP values into human-readable explanations.

**Key Features:**
- Simple language (no technical jargon)
- Maximum 3 sentences for summary
- Culturally appropriate examples
- Confidence-aware phrasing
- Feature name mapping (technical → simple)

**Example Output:**
```
"We are confident that the crop yield will be 5.2 tons per hectare. 
The main factors are rainfall amount, soil fertility, and fertilizer use. 
Rainfall amount (45% importance) increases the expected yield."
```

### 3. ConfidenceCalculator (`confidence_calculator.py`)
Calculates confidence scores from multiple sources.

**Confidence Factors:**
- Model variance (ensemble disagreement)
- Data freshness (days since last update)
- Data completeness (missing values)
- Historical accuracy (MAPE)

**Confidence Levels:**
- **High (≥70%)**: Reliable prediction, proceed with confidence
- **Moderate (50-70%)**: Reasonably reliable, consider backup scenarios
- **Low (<50%)**: High uncertainty, use with caution

### 4. ExplainabilityService (`explainability_service.py`)
Main orchestration layer that integrates all components.

**Key Features:**
- Single interface for all explainability needs
- Scenario-level explanations (all three models)
- S3 audit trail storage
- Key insights generation

## Installation

```bash
# Install dependencies
pip install shap scikit-learn tensorflow boto3

# Or use requirements.txt
pip install -r backend/requirements.txt
```

## Usage

### Basic Usage

```python
from ml.explainability import ExplainabilityService
import numpy as np

# Initialize service
service = ExplainabilityService(
    language='en',
    s3_bucket='gramsense-explainability',
    s3_prefix='explanations'
)

# Initialize model (do this once per model)
service.initialize_model(
    model_name='yield',
    model=trained_yield_model,
    background_data=training_data_sample,  # 100-500 samples
    feature_names=['rainfall_mm', 'soil_ph', 'temperature_c', ...],
    model_type='tree',  # 'tree', 'deep', 'linear', or 'kernel'
    historical_mape=15.0  # Optional: for confidence calculation
)

# Explain a single prediction
explanation = service.explain_prediction(
    model_name='yield',
    prediction_value=5.2,
    input_data=preprocessed_features,  # numpy array
    feature_values={'rainfall_mm': 850, 'soil_ph': 6.5, ...},  # Original values
    ensemble_predictions=[5.0, 5.1, 5.3, 5.2],  # Optional: for confidence
    data_freshness_days={'weather': 1, 'soil': 30},  # Optional
    data_completeness=0.95,  # Optional: 0-1
    data_sources=['IMD Weather API', 'Manual Soil Survey'],
    assumptions=['Normal monsoon arrival', 'No pest outbreaks'],
    save_to_s3=True,
    scenario_id='scenario_123'
)

# Access explanation components
print(explanation['summary'])  # Natural language summary
print(explanation['top_factors'])  # Top 3 factors with importance
print(explanation['confidence_score'])  # 0-100
print(explanation['confidence_statement'])  # Human-readable confidence
print(explanation['recommendation'])  # Action recommendations
```

### Scenario-Level Explanation

```python
# Explain complete scenario (all three models)
scenario_explanation = service.explain_scenario(
    scenario_id='scenario_123',
    yield_prediction={
        'prediction_value': 5.2,
        'input_data': yield_features,
        'feature_values': yield_feature_dict,
        'data_sources': ['IMD Weather', 'Soil Survey']
    },
    water_prediction={
        'prediction_value': 12.5,
        'input_data': water_features,
        'feature_values': water_feature_dict,
        'data_sources': ['IMD Weather', 'FAO Database']
    },
    income_prediction={
        'prediction_value': 52.0,
        'input_data': income_features,
        'feature_values': income_feature_dict,
        'data_sources': ['AGMARKNET', 'Yield Prediction']
    },
    save_to_s3=True
)

# Access scenario-level insights
print(scenario_explanation['overall_confidence'])
print(scenario_explanation['key_insights'])
print(scenario_explanation['explanations']['yield'])
print(scenario_explanation['explanations']['water'])
print(scenario_explanation['explanations']['income'])
```

### Feature Importance Summary

```python
# Get average feature importance across multiple samples
importance = service.get_feature_importance_summary(
    model_name='yield',
    input_data=validation_data  # Multiple samples
)

# importance = {'rainfall_mm': 0.35, 'soil_ph': 0.25, ...}
```

## Integration with Scenario Simulation

The explainability engine integrates with the scenario simulation workflow:

```python
# In scenario simulation service
from ml.explainability import ExplainabilityService

class ScenarioSimulator:
    def __init__(self):
        self.explainability = ExplainabilityService(
            s3_bucket='gramsense-explainability'
        )
        # Initialize models...
    
    def simulate_scenario(self, scenario_id, crop_allocations):
        # 1. Make predictions
        yield_pred = self.yield_model.predict(features)
        water_pred = self.water_model.predict(features)
        income_pred = self.income_model.predict(features)
        
        # 2. Generate explanations
        explanations = self.explainability.explain_scenario(
            scenario_id=scenario_id,
            yield_prediction={...},
            water_prediction={...},
            income_prediction={...}
        )
        
        # 3. Return predictions with explanations
        return {
            'predictions': {
                'yield': yield_pred,
                'water': water_pred,
                'income': income_pred
            },
            'explanations': explanations
        }
```

## API Endpoint Example

```python
from fastapi import APIRouter
from ml.explainability import ExplainabilityService

router = APIRouter()
explainability_service = ExplainabilityService()

@router.post("/api/v1/scenarios/{scenario_id}/simulate")
async def simulate_scenario(scenario_id: str, request: ScenarioRequest):
    # Run predictions
    predictions = run_predictions(request)
    
    # Generate explanations
    explanations = explainability_service.explain_scenario(
        scenario_id=scenario_id,
        yield_prediction=predictions['yield'],
        water_prediction=predictions['water'],
        income_prediction=predictions['income']
    )
    
    return {
        'scenario_id': scenario_id,
        'predictions': predictions,
        'explanations': explanations
    }
```

## Testing

Run the comprehensive test suite:

```bash
# Run all tests
python -m backend.ml.explainability.test_explainability

# Tests include:
# - SHAP explainer with Random Forest
# - Confidence calculator with different scenarios
# - Natural language explanation generation
# - Complete scenario explanation
```

## Output Format

### Explanation Dictionary

```python
{
    'model_name': 'yield',
    'prediction_value': 5.2,
    'timestamp': '2024-01-15T10:30:00Z',
    'scenario_id': 'scenario_123',
    
    # Natural language
    'summary': 'We are confident that the crop yield will be 5.2 tons per hectare...',
    'top_factors': [
        {'factor': 'rainfall amount', 'importance_pct': 45.0, 'impact': 'increases'},
        {'factor': 'soil fertility', 'importance_pct': 30.0, 'impact': 'increases'},
        {'factor': 'fertilizer use', 'importance_pct': 25.0, 'impact': 'decreases'}
    ],
    'full_explanation': '...',
    
    # Confidence
    'confidence_score': 75.5,
    'confidence_level': 'high',
    'confidence_statement': 'We are confident in this prediction...',
    'uncertainty_sources': [],
    'recommendation': {
        'recommendation': 'high_confidence',
        'message': 'Prediction is reliable. Proceed with confidence.',
        'suggested_actions': [...]
    },
    
    # Technical details
    'shap_values': [0.8, 0.5, -0.3, ...],
    'base_value': 4.5,
    'feature_contributions': {...},
    
    # Metadata
    'data_sources': ['IMD Weather API', 'Manual Soil Survey'],
    'assumptions': ['Normal monsoon arrival'],
    'data_freshness_days': {'weather': 1, 'soil': 30},
    'data_completeness': 0.95
}
```

## Requirements Mapping

This implementation satisfies:

- **Requirement 3.1**: Human-readable explanations with max 3 sentences ✅
- **Requirement 3.2**: Top 3 factors with importance percentages ✅
- **Requirement 3.3**: Data sources, assumptions, and confidence scores ✅
- **Requirement 3.4**: Uncertainty expression for confidence < 70% ✅
- **Requirement 3.5**: Simple language (no technical jargon) ✅
- **Requirement 21**: Confidence scores from ensemble variance ✅
- **Requirement 13**: Model transparency and explainability ✅

## S3 Audit Trail

Explanations are automatically saved to S3 for audit purposes:

```
s3://gramsense-explainability/
├── explanations/
│   ├── yield/
│   │   ├── scenario_123_20240115_103000.json
│   │   └── scenario_124_20240115_110000.json
│   ├── water/
│   │   └── ...
│   ├── income/
│   │   └── ...
│   └── scenarios/
│       ├── scenario_123_20240115_103000.json
│       └── scenario_124_20240115_110000.json
```

## Future Enhancements (Post-MVP)

- **Multi-language support**: Hindi, Marathi, Tamil, Telugu
- **Interactive explanations**: Allow users to explore feature impacts
- **Counterfactual explanations**: "What if rainfall was 100mm higher?"
- **Comparison explanations**: "Why is Scenario A better than Scenario B?"
- **Visual explanations**: SHAP force plots, waterfall charts
- **Personalized explanations**: Adapt to user's knowledge level

## Performance Considerations

- **SHAP calculation time**: 200-500ms per prediction
- **Batch processing**: Use `explain_batch()` for multiple predictions
- **Background data size**: 100-500 samples recommended (trade-off: accuracy vs speed)
- **Caching**: Cache explanations for common scenarios
- **Async processing**: Use Lambda/ECS for async explanation generation

## Troubleshooting

### SHAP calculation fails
- Check model type matches (`tree`, `deep`, `linear`, `kernel`)
- Ensure background data has same shape as input data
- For neural networks, use `DeepExplainer` with TensorFlow/PyTorch model

### Low confidence scores
- Check data freshness (stale data reduces confidence)
- Verify ensemble predictions have low variance
- Update historical MAPE if available

### Explanations not saving to S3
- Verify S3 bucket exists and has write permissions
- Check AWS credentials are configured
- Review CloudWatch logs for boto3 errors

## References

- [SHAP Documentation](https://shap.readthedocs.io/)
- [SHAP Paper](https://arxiv.org/abs/1705.07874)
- [GramSense AI Requirements](../../.kiro/specs/gramsense-ai/requirements.md)
- [GramSense AI Design](../../.kiro/specs/gramsense-ai/design.md)
