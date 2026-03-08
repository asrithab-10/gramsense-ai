"""
SHAP Explainability Engine for GramSense AI

This module provides explainability for ML predictions using SHAP (SHapley Additive exPlanations).
It generates human-readable explanations with top 3 features and confidence scores.
"""

from .shap_explainer import SHAPExplainer
from .explanation_generator import ExplanationGenerator
from .confidence_calculator import ConfidenceCalculator

__all__ = ['SHAPExplainer', 'ExplanationGenerator', 'ConfidenceCalculator']
