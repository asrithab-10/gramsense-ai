"""
Confidence Score Calculator

Calculates confidence scores from ensemble model variance and data quality metrics.
Confidence scores help users calibrate trust in predictions.

Confidence Score Formula:
- Base confidence from model variance (ensemble disagreement)
- Adjustments for data freshness, completeness, and quality
- Final score: 0-100 (higher = more confident)
"""

import numpy as np
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ConfidenceCalculator:
    """
    Calculates confidence scores for predictions
    
    Confidence is based on:
    1. Model variance (ensemble disagreement)
    2. Data freshness (how recent is the input data)
    3. Data completeness (missing values)
    4. Historical accuracy (if available)
    """
    
    def __init__(self):
        self.historical_accuracy = {}
    
    def calculate_confidence(
        self,
        model_name: str,
        prediction_variance: Optional[float] = None,
        ensemble_predictions: Optional[List[float]] = None,
        data_freshness_days: Optional[Dict[str, int]] = None,
        data_completeness: Optional[float] = None,
        historical_mape: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Calculate confidence score for a prediction
        
        Args:
            model_name: Name of the model ('yield', 'water', 'income')
            prediction_variance: Variance of ensemble predictions
            ensemble_predictions: List of predictions from ensemble members
            data_freshness_days: Dict mapping data sources to days since update
            data_completeness: Fraction of features with valid values (0-1)
            historical_mape: Historical MAPE for this model (if available)
            
        Returns:
            Dictionary containing:
                - confidence_score: Overall confidence (0-100)
                - model_confidence: Confidence from model variance
                - data_confidence: Confidence from data quality
                - uncertainty_sources: List of uncertainty sources
                - confidence_level: Text description (high/moderate/low)
        """
        # Calculate model confidence from variance
        model_confidence = self._calculate_model_confidence(
            model_name=model_name,
            prediction_variance=prediction_variance,
            ensemble_predictions=ensemble_predictions,
            historical_mape=historical_mape
        )
        
        # Calculate data confidence
        data_confidence = self._calculate_data_confidence(
            data_freshness_days=data_freshness_days,
            data_completeness=data_completeness
        )
        
        # Combine confidences (weighted average)
        # Model confidence is more important (70%) than data confidence (30%)
        overall_confidence = (0.7 * model_confidence) + (0.3 * data_confidence)
        
        # Identify uncertainty sources
        uncertainty_sources = self._identify_uncertainty_sources(
            model_confidence=model_confidence,
            data_confidence=data_confidence,
            data_freshness_days=data_freshness_days,
            data_completeness=data_completeness
        )
        
        # Determine confidence level
        if overall_confidence >= 70:
            confidence_level = 'high'
        elif overall_confidence >= 50:
            confidence_level = 'moderate'
        else:
            confidence_level = 'low'
        
        return {
            'confidence_score': round(overall_confidence, 1),
            'model_confidence': round(model_confidence, 1),
            'data_confidence': round(data_confidence, 1),
            'uncertainty_sources': uncertainty_sources,
            'confidence_level': confidence_level
        }
    
    def _calculate_model_confidence(
        self,
        model_name: str,
        prediction_variance: Optional[float],
        ensemble_predictions: Optional[List[float]],
        historical_mape: Optional[float]
    ) -> float:
        """
        Calculate confidence from model variance
        
        Lower variance = higher confidence
        """
        # If ensemble predictions provided, calculate variance
        if ensemble_predictions is not None and len(ensemble_predictions) > 1:
            prediction_variance = np.var(ensemble_predictions)
            mean_prediction = np.mean(ensemble_predictions)
            
            # Coefficient of variation (normalized variance)
            if mean_prediction != 0:
                cv = np.sqrt(prediction_variance) / abs(mean_prediction)
            else:
                cv = 0.0
        elif prediction_variance is not None:
            # Use provided variance
            cv = np.sqrt(prediction_variance) / 10.0  # Normalize
        else:
            # No variance information, use historical accuracy
            if historical_mape is not None:
                # Convert MAPE to confidence (lower MAPE = higher confidence)
                # MAPE 0% = 100% confidence, MAPE 50% = 0% confidence
                return max(0, 100 - (historical_mape * 2))
            else:
                # Default moderate confidence
                return 60.0
        
        # Convert CV to confidence score
        # CV = 0 → confidence = 100
        # CV = 0.5 → confidence = 0
        confidence = max(0, 100 * (1 - min(cv / 0.5, 1.0)))
        
        # Adjust based on historical accuracy if available
        if historical_mape is not None:
            historical_confidence = max(0, 100 - (historical_mape * 2))
            # Blend current and historical confidence
            confidence = 0.7 * confidence + 0.3 * historical_confidence
        
        return confidence
    
    def _calculate_data_confidence(
        self,
        data_freshness_days: Optional[Dict[str, int]],
        data_completeness: Optional[float]
    ) -> float:
        """
        Calculate confidence from data quality
        
        Factors:
        - Data freshness (recent data = higher confidence)
        - Data completeness (no missing values = higher confidence)
        """
        confidence_components = []
        
        # Freshness confidence
        if data_freshness_days:
            freshness_scores = []
            for source, days in data_freshness_days.items():
                if days <= 1:
                    score = 100  # Fresh data
                elif days <= 7:
                    score = 90  # Recent data
                elif days <= 30:
                    score = 70  # Acceptable
                elif days <= 90:
                    score = 50  # Stale
                else:
                    score = 30  # Very stale
                freshness_scores.append(score)
            
            # Use minimum freshness (weakest link)
            freshness_confidence = min(freshness_scores) if freshness_scores else 80
            confidence_components.append(freshness_confidence)
        
        # Completeness confidence
        if data_completeness is not None:
            # Convert completeness (0-1) to confidence (0-100)
            completeness_confidence = data_completeness * 100
            confidence_components.append(completeness_confidence)
        
        # If no data quality info, assume moderate confidence
        if not confidence_components:
            return 70.0
        
        # Return average of components
        return sum(confidence_components) / len(confidence_components)
    
    def _identify_uncertainty_sources(
        self,
        model_confidence: float,
        data_confidence: float,
        data_freshness_days: Optional[Dict[str, int]],
        data_completeness: Optional[float]
    ) -> List[str]:
        """
        Identify specific sources of uncertainty
        
        Returns list of human-readable uncertainty sources
        """
        sources = []
        
        # Model uncertainty
        if model_confidence < 60:
            sources.append("High model uncertainty - predictions vary significantly")
        elif model_confidence < 70:
            sources.append("Moderate model uncertainty")
        
        # Data freshness
        if data_freshness_days:
            stale_sources = [
                source for source, days in data_freshness_days.items()
                if days > 7
            ]
            if stale_sources:
                sources.append(
                    f"Stale data from: {', '.join(stale_sources)}"
                )
        
        # Data completeness
        if data_completeness is not None and data_completeness < 0.9:
            missing_pct = (1 - data_completeness) * 100
            sources.append(f"Missing {missing_pct:.0f}% of input data")
        
        # If no specific sources identified but confidence is low
        if not sources and (model_confidence < 70 or data_confidence < 70):
            sources.append("Limited historical data for this scenario")
        
        return sources
    
    def calculate_ensemble_confidence(
        self,
        predictions: List[float],
        model_name: str
    ) -> Dict[str, Any]:
        """
        Calculate confidence from ensemble predictions
        
        Args:
            predictions: List of predictions from ensemble members
            model_name: Name of the model
            
        Returns:
            Confidence metrics including score and prediction range
        """
        if len(predictions) < 2:
            return {
                'confidence_score': 60.0,
                'prediction_mean': predictions[0] if predictions else 0.0,
                'prediction_std': 0.0,
                'prediction_range': None
            }
        
        predictions_array = np.array(predictions)
        
        mean_pred = np.mean(predictions_array)
        std_pred = np.std(predictions_array)
        
        # Calculate confidence from variance
        confidence_result = self.calculate_confidence(
            model_name=model_name,
            ensemble_predictions=predictions
        )
        
        # Calculate prediction range (10th to 90th percentile)
        p10 = np.percentile(predictions_array, 10)
        p90 = np.percentile(predictions_array, 90)
        
        return {
            'confidence_score': confidence_result['confidence_score'],
            'prediction_mean': float(mean_pred),
            'prediction_std': float(std_pred),
            'prediction_range': {
                'lower': float(p10),
                'upper': float(p90),
                'median': float(np.median(predictions_array))
            },
            'uncertainty_sources': confidence_result['uncertainty_sources']
        }
    
    def update_historical_accuracy(
        self,
        model_name: str,
        mape: float
    ):
        """
        Update historical accuracy for a model
        
        Args:
            model_name: Name of the model
            mape: Mean Absolute Percentage Error from validation
        """
        self.historical_accuracy[model_name] = mape
        logger.info(f"Updated historical accuracy for {model_name}: MAPE = {mape:.2f}%")
    
    def get_confidence_threshold_recommendation(
        self,
        confidence_score: float
    ) -> Dict[str, Any]:
        """
        Get recommendation based on confidence score
        
        Args:
            confidence_score: Confidence score (0-100)
            
        Returns:
            Dictionary with recommendation and suggested actions
        """
        if confidence_score >= 80:
            return {
                'recommendation': 'high_confidence',
                'message': 'Prediction is reliable. Proceed with confidence.',
                'suggested_actions': [
                    'Use this prediction for planning',
                    'Share with community for decision-making'
                ]
            }
        elif confidence_score >= 70:
            return {
                'recommendation': 'moderate_confidence',
                'message': 'Prediction is reasonably reliable. Consider as primary scenario.',
                'suggested_actions': [
                    'Use as primary scenario',
                    'Consider creating backup scenarios',
                    'Monitor data updates'
                ]
            }
        elif confidence_score >= 50:
            return {
                'recommendation': 'low_confidence',
                'message': 'Prediction has moderate uncertainty. Create multiple scenarios.',
                'suggested_actions': [
                    'Create multiple scenarios',
                    'Wait for more recent data if possible',
                    'Consult with agricultural experts',
                    'Use conservative estimates'
                ]
            }
        else:
            return {
                'recommendation': 'very_low_confidence',
                'message': 'Prediction has high uncertainty. Use with extreme caution.',
                'suggested_actions': [
                    'Wait for more data before making decisions',
                    'Rely on traditional knowledge and expert advice',
                    'Consider this as one of many possible outcomes',
                    'Do not use as sole basis for decisions'
                ]
            }
