"""
SHAP Explainer - Core explainability engine using SHAP library

This module calculates SHAP values for predictions from all three ML models:
- Yield Predictor (Random Forest)
- Water Consumption Predictor (Physics-informed NN)
- Income Predictor (Ensemble)

SHAP values provide feature importance for individual predictions, enabling
transparent explanations of why the model made specific predictions.
"""

import numpy as np
import pandas as pd
import shap
from typing import Dict, List, Tuple, Any, Optional
import logging

logger = logging.getLogger(__name__)


class SHAPExplainer:
    """
    SHAP-based explainability engine for GramSense AI models
    
    Generates SHAP values to explain individual predictions and identify
    the top 3 most important features for each prediction.
    """
    
    def __init__(self):
        self.explainers = {}
        self.feature_names = {}
        
    def initialize_explainer(
        self,
        model_name: str,
        model: Any,
        background_data: np.ndarray,
        feature_names: List[str],
        model_type: str = 'tree'
    ):
        """
        Initialize SHAP explainer for a specific model
        
        Args:
            model_name: Name of the model ('yield', 'water', 'income')
            model: Trained model object
            background_data: Background dataset for SHAP (typically training data sample)
            feature_names: List of feature names
            model_type: Type of model ('tree', 'deep', 'linear', 'kernel')
        """
        logger.info(f"Initializing SHAP explainer for {model_name} model (type: {model_type})")
        
        try:
            if model_type == 'tree':
                # For Random Forest and Gradient Boosting
                explainer = shap.TreeExplainer(model)
            elif model_type == 'deep':
                # For Neural Networks (water consumption model)
                explainer = shap.DeepExplainer(model, background_data)
            elif model_type == 'linear':
                # For Linear Regression
                explainer = shap.LinearExplainer(model, background_data)
            elif model_type == 'kernel':
                # Model-agnostic explainer (slower but works for any model)
                explainer = shap.KernelExplainer(model.predict, background_data)
            else:
                raise ValueError(f"Unsupported model type: {model_type}")
            
            self.explainers[model_name] = explainer
            self.feature_names[model_name] = feature_names
            
            logger.info(f"Successfully initialized SHAP explainer for {model_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize SHAP explainer for {model_name}: {str(e)}")
            raise
    
    def explain_prediction(
        self,
        model_name: str,
        input_data: np.ndarray,
        feature_values: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate SHAP explanation for a single prediction
        
        Args:
            model_name: Name of the model ('yield', 'water', 'income')
            input_data: Input features for prediction (preprocessed)
            feature_values: Optional dict of original feature values for display
            
        Returns:
            Dictionary containing:
                - shap_values: SHAP values for each feature
                - base_value: Base prediction value
                - top_features: Top 3 features with their SHAP values and importance
                - feature_contributions: All features with their contributions
        """
        if model_name not in self.explainers:
            raise ValueError(f"No explainer initialized for model: {model_name}")
        
        explainer = self.explainers[model_name]
        feature_names = self.feature_names[model_name]
        
        try:
            # Calculate SHAP values
            shap_values = explainer.shap_values(input_data)
            
            # Handle different SHAP value formats
            if isinstance(shap_values, list):
                # For multi-output models, take first output
                shap_values = shap_values[0]
            
            # Ensure we have a 1D array for single prediction
            if len(shap_values.shape) > 1:
                shap_values = shap_values[0]
            
            # Get base value (expected value)
            if hasattr(explainer, 'expected_value'):
                base_value = explainer.expected_value
                if isinstance(base_value, np.ndarray):
                    base_value = float(base_value[0])
                else:
                    base_value = float(base_value)
            else:
                base_value = 0.0
            
            # Create feature contributions dictionary
            feature_contributions = {}
            for i, (feature_name, shap_value) in enumerate(zip(feature_names, shap_values)):
                feature_contributions[feature_name] = {
                    'shap_value': float(shap_value),
                    'abs_shap_value': float(abs(shap_value)),
                    'feature_value': feature_values.get(feature_name) if feature_values else None
                }
            
            # Get top 3 features by absolute SHAP value
            top_features = self._get_top_features(
                feature_contributions,
                top_n=3
            )
            
            # Calculate total absolute SHAP for normalization
            total_abs_shap = sum(abs(sv) for sv in shap_values)
            
            # Add importance percentages
            for feature in top_features:
                if total_abs_shap > 0:
                    feature['importance_pct'] = (feature['abs_shap_value'] / total_abs_shap) * 100
                else:
                    feature['importance_pct'] = 0.0
            
            result = {
                'shap_values': shap_values.tolist(),
                'base_value': base_value,
                'top_features': top_features,
                'feature_contributions': feature_contributions,
                'total_abs_shap': float(total_abs_shap)
            }
            
            logger.debug(f"Generated SHAP explanation for {model_name}: top features = {[f['feature_name'] for f in top_features]}")
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to generate SHAP explanation for {model_name}: {str(e)}")
            raise
    
    def _get_top_features(
        self,
        feature_contributions: Dict[str, Dict],
        top_n: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Extract top N features by absolute SHAP value
        
        Args:
            feature_contributions: Dictionary of feature contributions
            top_n: Number of top features to return
            
        Returns:
            List of top features with their SHAP values and metadata
        """
        # Sort features by absolute SHAP value
        sorted_features = sorted(
            feature_contributions.items(),
            key=lambda x: x[1]['abs_shap_value'],
            reverse=True
        )
        
        # Take top N
        top_features = []
        for feature_name, contribution in sorted_features[:top_n]:
            top_features.append({
                'feature_name': feature_name,
                'shap_value': contribution['shap_value'],
                'abs_shap_value': contribution['abs_shap_value'],
                'feature_value': contribution['feature_value'],
                'direction': 'increases' if contribution['shap_value'] > 0 else 'decreases'
            })
        
        return top_features
    
    def explain_batch(
        self,
        model_name: str,
        input_data: np.ndarray,
        batch_feature_values: Optional[List[Dict[str, Any]]] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate SHAP explanations for a batch of predictions
        
        Args:
            model_name: Name of the model
            input_data: Batch of input features (n_samples, n_features)
            batch_feature_values: Optional list of feature value dicts for each sample
            
        Returns:
            List of explanation dictionaries, one per sample
        """
        if model_name not in self.explainers:
            raise ValueError(f"No explainer initialized for model: {model_name}")
        
        explanations = []
        
        for i in range(len(input_data)):
            sample = input_data[i:i+1]  # Keep 2D shape
            feature_values = batch_feature_values[i] if batch_feature_values else None
            
            explanation = self.explain_prediction(
                model_name=model_name,
                input_data=sample,
                feature_values=feature_values
            )
            
            explanations.append(explanation)
        
        return explanations
    
    def get_feature_importance_summary(
        self,
        model_name: str,
        input_data: np.ndarray
    ) -> Dict[str, float]:
        """
        Calculate average feature importance across multiple samples
        
        Args:
            model_name: Name of the model
            input_data: Batch of input features
            
        Returns:
            Dictionary mapping feature names to average absolute SHAP values
        """
        if model_name not in self.explainers:
            raise ValueError(f"No explainer initialized for model: {model_name}")
        
        explainer = self.explainers[model_name]
        feature_names = self.feature_names[model_name]
        
        # Calculate SHAP values for batch
        shap_values = explainer.shap_values(input_data)
        
        # Handle different formats
        if isinstance(shap_values, list):
            shap_values = shap_values[0]
        
        # Calculate mean absolute SHAP values
        mean_abs_shap = np.abs(shap_values).mean(axis=0)
        
        # Create feature importance dictionary
        feature_importance = {
            feature_name: float(importance)
            for feature_name, importance in zip(feature_names, mean_abs_shap)
        }
        
        # Sort by importance
        feature_importance = dict(
            sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        )
        
        return feature_importance
    
    def save_explanation(
        self,
        explanation: Dict[str, Any],
        output_path: str
    ):
        """
        Save SHAP explanation to file for audit trail
        
        Args:
            explanation: Explanation dictionary from explain_prediction
            output_path: Path to save explanation (JSON format)
        """
        import json
        from pathlib import Path
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(explanation, f, indent=2)
        
        logger.info(f"Saved SHAP explanation to {output_path}")
