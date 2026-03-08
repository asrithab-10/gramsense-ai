"""
Explainability Service - Main orchestration layer

This service integrates SHAP explainer, explanation generator, and confidence calculator
to provide complete explainability for all predictions.

Usage:
    service = ExplainabilityService()
    service.initialize_models(yield_model, water_model, income_model, background_data)
    
    explanation = service.explain_prediction(
        model_name='yield',
        prediction_value=5.2,
        input_data=features,
        feature_values=feature_dict
    )
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
import logging
from pathlib import Path
import json
from datetime import datetime

from .shap_explainer import SHAPExplainer
from .explanation_generator import ExplanationGenerator
from .confidence_calculator import ConfidenceCalculator

logger = logging.getLogger(__name__)


class ExplainabilityService:
    """
    Main explainability service that orchestrates all explainability components
    
    Provides:
    - SHAP-based feature importance
    - Natural language explanations
    - Confidence scores
    - Audit trail storage
    """
    
    def __init__(
        self,
        language: str = 'en',
        s3_bucket: Optional[str] = None,
        s3_prefix: str = 'explainability'
    ):
        """
        Initialize explainability service
        
        Args:
            language: Language for explanations ('en' for MVP)
            s3_bucket: S3 bucket for storing explanations (audit trail)
            s3_prefix: S3 prefix for explanation files
        """
        self.shap_explainer = SHAPExplainer()
        self.explanation_generator = ExplanationGenerator(language=language)
        self.confidence_calculator = ConfidenceCalculator()
        
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix
        self.initialized_models = set()
        
        logger.info(f"Initialized ExplainabilityService (language: {language})")
    
    def initialize_model(
        self,
        model_name: str,
        model: Any,
        background_data: np.ndarray,
        feature_names: List[str],
        model_type: str = 'tree',
        historical_mape: Optional[float] = None
    ):
        """
        Initialize explainability for a specific model
        
        Args:
            model_name: Name of the model ('yield', 'water', 'income')
            model: Trained model object
            background_data: Background dataset for SHAP (sample of training data)
            feature_names: List of feature names
            model_type: Type of model ('tree', 'deep', 'linear', 'kernel')
            historical_mape: Historical MAPE for confidence calculation
        """
        logger.info(f"Initializing explainability for {model_name} model")
        
        # Initialize SHAP explainer
        self.shap_explainer.initialize_explainer(
            model_name=model_name,
            model=model,
            background_data=background_data,
            feature_names=feature_names,
            model_type=model_type
        )
        
        # Update historical accuracy if provided
        if historical_mape is not None:
            self.confidence_calculator.update_historical_accuracy(
                model_name=model_name,
                mape=historical_mape
            )
        
        self.initialized_models.add(model_name)
        logger.info(f"Successfully initialized explainability for {model_name}")
    
    def explain_prediction(
        self,
        model_name: str,
        prediction_value: float,
        input_data: np.ndarray,
        feature_values: Optional[Dict[str, Any]] = None,
        ensemble_predictions: Optional[List[float]] = None,
        data_freshness_days: Optional[Dict[str, int]] = None,
        data_completeness: Optional[float] = None,
        data_sources: Optional[List[str]] = None,
        assumptions: Optional[List[str]] = None,
        save_to_s3: bool = True,
        scenario_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate complete explanation for a prediction
        
        Args:
            model_name: Name of the model ('yield', 'water', 'income')
            prediction_value: The predicted value
            input_data: Preprocessed input features
            feature_values: Original feature values for display
            ensemble_predictions: List of predictions from ensemble (for confidence)
            data_freshness_days: Dict mapping data sources to days since update
            data_completeness: Fraction of features with valid values
            data_sources: List of data sources used
            assumptions: List of key assumptions
            save_to_s3: Whether to save explanation to S3 for audit trail
            scenario_id: Optional scenario ID for audit trail
            
        Returns:
            Complete explanation dictionary with SHAP values, natural language,
            confidence scores, and metadata
        """
        if model_name not in self.initialized_models:
            raise ValueError(f"Model {model_name} not initialized. Call initialize_model() first.")
        
        logger.info(f"Generating explanation for {model_name} prediction: {prediction_value}")
        
        # 1. Generate SHAP explanation
        shap_explanation = self.shap_explainer.explain_prediction(
            model_name=model_name,
            input_data=input_data,
            feature_values=feature_values
        )
        
        # 2. Calculate confidence score
        confidence_result = self.confidence_calculator.calculate_confidence(
            model_name=model_name,
            ensemble_predictions=ensemble_predictions,
            data_freshness_days=data_freshness_days,
            data_completeness=data_completeness
        )
        
        # 3. Generate natural language explanation
        nl_explanation = self.explanation_generator.generate_explanation(
            model_name=model_name,
            prediction_value=prediction_value,
            shap_explanation=shap_explanation,
            confidence_score=confidence_result['confidence_score'],
            data_sources=data_sources,
            assumptions=assumptions
        )
        
        # 4. Get confidence-based recommendation
        recommendation = self.confidence_calculator.get_confidence_threshold_recommendation(
            confidence_score=confidence_result['confidence_score']
        )
        
        # 5. Assemble complete explanation
        complete_explanation = {
            'model_name': model_name,
            'prediction_value': prediction_value,
            'timestamp': datetime.utcnow().isoformat(),
            'scenario_id': scenario_id,
            
            # Natural language explanation
            'summary': nl_explanation['summary'],
            'top_factors': nl_explanation['top_factors'],
            'full_explanation': nl_explanation['full_explanation'],
            
            # Confidence information
            'confidence_score': confidence_result['confidence_score'],
            'confidence_level': confidence_result['confidence_level'],
            'confidence_statement': nl_explanation['confidence_statement'],
            'uncertainty_sources': confidence_result['uncertainty_sources'],
            'recommendation': recommendation,
            
            # Technical details
            'shap_values': shap_explanation['shap_values'],
            'base_value': shap_explanation['base_value'],
            'feature_contributions': shap_explanation['feature_contributions'],
            
            # Metadata
            'data_sources': data_sources or [],
            'assumptions': assumptions or [],
            'data_freshness_days': data_freshness_days or {},
            'data_completeness': data_completeness
        }
        
        # 6. Save to S3 for audit trail
        if save_to_s3 and self.s3_bucket:
            self._save_to_s3(complete_explanation, model_name, scenario_id)
        
        logger.info(
            f"Generated explanation for {model_name}: "
            f"confidence={confidence_result['confidence_score']:.1f}%, "
            f"top_factors={[f['factor'] for f in nl_explanation['top_factors']]}"
        )
        
        return complete_explanation
    
    def explain_scenario(
        self,
        scenario_id: str,
        yield_prediction: Dict[str, Any],
        water_prediction: Dict[str, Any],
        income_prediction: Dict[str, Any],
        save_to_s3: bool = True
    ) -> Dict[str, Any]:
        """
        Generate explanations for all predictions in a scenario
        
        Args:
            scenario_id: Unique scenario identifier
            yield_prediction: Dict with yield prediction details
            water_prediction: Dict with water prediction details
            income_prediction: Dict with income prediction details
            save_to_s3: Whether to save to S3
            
        Returns:
            Dictionary with explanations for all three predictions
        """
        logger.info(f"Generating explanations for scenario {scenario_id}")
        
        explanations = {}
        
        # Explain yield prediction
        if yield_prediction:
            explanations['yield'] = self.explain_prediction(
                model_name='yield',
                scenario_id=scenario_id,
                save_to_s3=save_to_s3,
                **yield_prediction
            )
        
        # Explain water prediction
        if water_prediction:
            explanations['water'] = self.explain_prediction(
                model_name='water',
                scenario_id=scenario_id,
                save_to_s3=save_to_s3,
                **water_prediction
            )
        
        # Explain income prediction
        if income_prediction:
            explanations['income'] = self.explain_prediction(
                model_name='income',
                scenario_id=scenario_id,
                save_to_s3=save_to_s3,
                **income_prediction
            )
        
        # Create scenario-level summary
        scenario_explanation = {
            'scenario_id': scenario_id,
            'timestamp': datetime.utcnow().isoformat(),
            'explanations': explanations,
            'overall_confidence': self._calculate_overall_confidence(explanations),
            'key_insights': self._generate_key_insights(explanations)
        }
        
        # Save scenario explanation
        if save_to_s3 and self.s3_bucket:
            self._save_scenario_to_s3(scenario_explanation, scenario_id)
        
        return scenario_explanation
    
    def _calculate_overall_confidence(
        self,
        explanations: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate overall confidence across all predictions"""
        confidence_scores = [
            exp['confidence_score']
            for exp in explanations.values()
            if 'confidence_score' in exp
        ]
        
        if not confidence_scores:
            return {'score': 0, 'level': 'unknown'}
        
        # Use minimum confidence (weakest link)
        min_confidence = min(confidence_scores)
        avg_confidence = sum(confidence_scores) / len(confidence_scores)
        
        if min_confidence >= 70:
            level = 'high'
        elif min_confidence >= 50:
            level = 'moderate'
        else:
            level = 'low'
        
        return {
            'score': round(avg_confidence, 1),
            'minimum_score': round(min_confidence, 1),
            'level': level,
            'message': f"Overall confidence is {level} (average: {avg_confidence:.0f}%, minimum: {min_confidence:.0f}%)"
        }
    
    def _generate_key_insights(
        self,
        explanations: Dict[str, Dict[str, Any]]
    ) -> List[str]:
        """Generate key insights from all explanations"""
        insights = []
        
        # Collect all top factors
        all_factors = {}
        for model_name, exp in explanations.items():
            if 'top_factors' in exp:
                for factor in exp['top_factors']:
                    factor_name = factor['factor']
                    if factor_name not in all_factors:
                        all_factors[factor_name] = []
                    all_factors[factor_name].append({
                        'model': model_name,
                        'importance': factor['importance_pct']
                    })
        
        # Find factors that appear in multiple models
        common_factors = {
            factor: models
            for factor, models in all_factors.items()
            if len(models) > 1
        }
        
        if common_factors:
            for factor, models in common_factors.items():
                model_names = [m['model'] for m in models]
                insights.append(
                    f"{factor.capitalize()} is important for {' and '.join(model_names)} predictions"
                )
        
        # Check for low confidence predictions
        low_confidence = [
            model_name
            for model_name, exp in explanations.items()
            if exp.get('confidence_score', 100) < 60
        ]
        
        if low_confidence:
            insights.append(
                f"High uncertainty in {', '.join(low_confidence)} predictions - consider multiple scenarios"
            )
        
        return insights
    
    def _save_to_s3(
        self,
        explanation: Dict[str, Any],
        model_name: str,
        scenario_id: Optional[str]
    ):
        """Save explanation to S3 for audit trail"""
        try:
            import boto3
            
            s3_client = boto3.client('s3')
            
            # Generate S3 key
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            scenario_part = f"scenario_{scenario_id}" if scenario_id else "prediction"
            s3_key = f"{self.s3_prefix}/{model_name}/{scenario_part}_{timestamp}.json"
            
            # Upload to S3
            s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=json.dumps(explanation, indent=2),
                ContentType='application/json'
            )
            
            logger.info(f"Saved explanation to s3://{self.s3_bucket}/{s3_key}")
            
        except Exception as e:
            logger.error(f"Failed to save explanation to S3: {str(e)}")
    
    def _save_scenario_to_s3(
        self,
        scenario_explanation: Dict[str, Any],
        scenario_id: str
    ):
        """Save complete scenario explanation to S3"""
        try:
            import boto3
            
            s3_client = boto3.client('s3')
            
            # Generate S3 key
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            s3_key = f"{self.s3_prefix}/scenarios/scenario_{scenario_id}_{timestamp}.json"
            
            # Upload to S3
            s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=json.dumps(scenario_explanation, indent=2),
                ContentType='application/json'
            )
            
            logger.info(f"Saved scenario explanation to s3://{self.s3_bucket}/{s3_key}")
            
        except Exception as e:
            logger.error(f"Failed to save scenario explanation to S3: {str(e)}")
    
    def get_feature_importance_summary(
        self,
        model_name: str,
        input_data: np.ndarray
    ) -> Dict[str, float]:
        """
        Get average feature importance across multiple samples
        
        Useful for understanding general model behavior
        """
        if model_name not in self.initialized_models:
            raise ValueError(f"Model {model_name} not initialized")
        
        return self.shap_explainer.get_feature_importance_summary(
            model_name=model_name,
            input_data=input_data
        )
