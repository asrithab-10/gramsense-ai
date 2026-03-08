"""
Natural Language Explanation Generator

Converts SHAP values and feature importance into human-readable explanations
in simple language. Avoids technical jargon and uses culturally appropriate examples.

For MVP: English only
Future: Multi-language support (Hindi, Marathi, Tamil, Telugu)
"""

from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ExplanationGenerator:
    """
    Generates natural language explanations from SHAP values
    
    Follows requirements:
    - Maximum 3 sentences
    - Top 3 factors with importance percentages
    - Simple language (no technical terms)
    - Clear uncertainty expression when confidence < 70%
    """
    
    # Feature name mappings: technical -> simple language
    FEATURE_DISPLAY_NAMES = {
        # Yield predictor features
        'crop_type': 'crop choice',
        'season': 'growing season',
        'soil_ph': 'soil acidity',
        'soil_organic_carbon': 'soil fertility',
        'soil_sand': 'sandy soil',
        'soil_silt': 'silty soil',
        'soil_clay': 'clay soil',
        'rainfall_mm': 'rainfall amount',
        'avg_temperature_c': 'temperature',
        'rainfall_cv': 'rainfall consistency',
        'irrigation_available': 'irrigation access',
        'fertilizer_kg_per_ha': 'fertilizer use',
        'historical_yield_3yr': 'past yields',
        'planting_day_of_year': 'planting time',
        
        # Water consumption features
        'temperature_c': 'temperature',
        'humidity_pct': 'humidity',
        'wind_speed_ms': 'wind speed',
        'solar_radiation_mj': 'sunlight',
        'soil_field_capacity': 'soil water holding',
        'soil_wilting_point': 'soil dryness point',
        'irrigation_efficiency_pct': 'irrigation efficiency',
        'area_hectares': 'farm area',
        'season_days': 'growing period',
        'growth_stage': 'crop growth stage',
        'irrigation_method': 'irrigation method',
        'physics_baseline_ml': 'water needed',
        'et0_mm_day': 'evaporation rate',
        'kc': 'crop water factor',
        
        # Income predictor features
        'predicted_yield_tons_per_ha': 'expected yield',
        'current_price_inr_per_quintal': 'current market price',
        'price_trend_3yr': 'price trend',
        'historical_avg_price_3yr': 'average price',
        'village_production_tons': 'village production',
        'distance_to_mandi_km': 'distance to market',
        'quality_multiplier': 'crop quality',
        'is_organic': 'organic farming'
    }
    
    # Direction phrases for positive/negative impacts
    DIRECTION_PHRASES = {
        'increases': {
            'yield': 'increases the expected yield',
            'water': 'increases water consumption',
            'income': 'increases expected income'
        },
        'decreases': {
            'yield': 'decreases the expected yield',
            'water': 'reduces water consumption',
            'income': 'decreases expected income'
        }
    }
    
    def __init__(self, language: str = 'en'):
        """
        Initialize explanation generator
        
        Args:
            language: Language code ('en' for MVP, future: 'hi', 'mr', 'ta', 'te')
        """
        self.language = language
        if language != 'en':
            logger.warning(f"Language '{language}' not yet supported, falling back to English")
            self.language = 'en'
    
    def generate_explanation(
        self,
        model_name: str,
        prediction_value: float,
        shap_explanation: Dict[str, Any],
        confidence_score: float,
        data_sources: Optional[List[str]] = None,
        assumptions: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Generate complete natural language explanation
        
        Args:
            model_name: Name of the model ('yield', 'water', 'income')
            prediction_value: The predicted value
            shap_explanation: SHAP explanation from SHAPExplainer
            confidence_score: Confidence score (0-100)
            data_sources: List of data sources used
            assumptions: List of key assumptions
            
        Returns:
            Dictionary containing:
                - summary: 1-3 sentence explanation
                - top_factors: Top 3 factors with importance
                - confidence_statement: Confidence level statement
                - data_sources: Data sources used
                - assumptions: Key assumptions
                - full_explanation: Detailed explanation
        """
        top_features = shap_explanation['top_features']
        
        # Generate summary explanation
        summary = self._generate_summary(
            model_name=model_name,
            prediction_value=prediction_value,
            top_features=top_features,
            confidence_score=confidence_score
        )
        
        # Format top factors
        top_factors = self._format_top_factors(top_features)
        
        # Generate confidence statement
        confidence_statement = self._generate_confidence_statement(confidence_score)
        
        # Generate full explanation
        full_explanation = self._generate_full_explanation(
            model_name=model_name,
            prediction_value=prediction_value,
            top_features=top_features,
            confidence_score=confidence_score
        )
        
        return {
            'summary': summary,
            'top_factors': top_factors,
            'confidence_statement': confidence_statement,
            'confidence_score': confidence_score,
            'data_sources': data_sources or [],
            'assumptions': assumptions or [],
            'full_explanation': full_explanation
        }
    
    def _generate_summary(
        self,
        model_name: str,
        prediction_value: float,
        top_features: List[Dict],
        confidence_score: float
    ) -> str:
        """Generate 1-3 sentence summary explanation"""
        
        # Get prediction type and unit
        pred_info = self._get_prediction_info(model_name, prediction_value)
        
        # Get top 3 feature names in simple language
        top_factor_names = [
            self._get_display_name(f['feature_name'])
            for f in top_features[:3]
        ]
        
        # Build summary
        if confidence_score >= 70:
            confidence_phrase = "We are confident that"
        elif confidence_score >= 50:
            confidence_phrase = "We estimate that"
        else:
            confidence_phrase = "With high uncertainty, we estimate that"
        
        summary = (
            f"{confidence_phrase} {pred_info['description']}. "
            f"The main factors are {', '.join(top_factor_names[:2])}, and {top_factor_names[2]}."
        )
        
        # Add uncertainty note if low confidence
        if confidence_score < 70:
            summary += f" This prediction has {'moderate' if confidence_score >= 50 else 'high'} uncertainty."
        
        return summary
    
    def _generate_full_explanation(
        self,
        model_name: str,
        prediction_value: float,
        top_features: List[Dict],
        confidence_score: float
    ) -> str:
        """Generate detailed explanation with feature impacts"""
        
        pred_info = self._get_prediction_info(model_name, prediction_value)
        
        explanation_parts = [
            f"Prediction: {pred_info['description']}",
            "",
            "Key factors influencing this prediction:",
            ""
        ]
        
        for i, feature in enumerate(top_features[:3], 1):
            feature_name = self._get_display_name(feature['feature_name'])
            importance = feature['importance_pct']
            direction = feature['direction']
            
            # Get direction phrase
            direction_phrase = self.DIRECTION_PHRASES[direction].get(
                model_name,
                f"{direction} the prediction"
            )
            
            # Format feature value if available
            value_str = ""
            if feature['feature_value'] is not None:
                value_str = f" (value: {feature['feature_value']})"
            
            explanation_parts.append(
                f"{i}. {feature_name.capitalize()}{value_str} - "
                f"{importance:.1f}% importance - {direction_phrase}"
            )
        
        explanation_parts.extend([
            "",
            f"Confidence: {confidence_score:.0f}%",
            self._generate_confidence_statement(confidence_score)
        ])
        
        return "\n".join(explanation_parts)
    
    def _format_top_factors(self, top_features: List[Dict]) -> List[Dict[str, Any]]:
        """Format top factors for display"""
        formatted = []
        
        for feature in top_features[:3]:
            formatted.append({
                'factor': self._get_display_name(feature['feature_name']),
                'importance_pct': round(feature['importance_pct'], 1),
                'impact': feature['direction'],
                'technical_name': feature['feature_name']
            })
        
        return formatted
    
    def _generate_confidence_statement(self, confidence_score: float) -> str:
        """Generate confidence level statement"""
        if confidence_score >= 80:
            return "We are highly confident in this prediction based on reliable data and strong patterns."
        elif confidence_score >= 70:
            return "We are confident in this prediction, though some uncertainty remains."
        elif confidence_score >= 60:
            return "We are moderately confident in this prediction. Consider this as one possible outcome."
        elif confidence_score >= 50:
            return "This prediction has moderate uncertainty. We recommend considering multiple scenarios."
        else:
            return "This prediction has high uncertainty due to limited data or high variability. Use with caution."
    
    def _get_prediction_info(self, model_name: str, value: float) -> Dict[str, str]:
        """Get prediction description and unit"""
        if model_name == 'yield':
            return {
                'description': f"the crop yield will be {value:.2f} tons per hectare",
                'unit': 'tons/ha',
                'value': value
            }
        elif model_name == 'water':
            return {
                'description': f"the water consumption will be {value:.2f} million liters",
                'unit': 'million liters',
                'value': value
            }
        elif model_name == 'income':
            return {
                'description': f"the gross income will be ₹{value:.2f} lakhs",
                'unit': 'lakhs INR',
                'value': value
            }
        else:
            return {
                'description': f"the predicted value is {value:.2f}",
                'unit': '',
                'value': value
            }
    
    def _get_display_name(self, technical_name: str) -> str:
        """Convert technical feature name to simple display name"""
        return self.FEATURE_DISPLAY_NAMES.get(technical_name, technical_name.replace('_', ' '))
    
    def generate_data_sources_text(self, data_sources: List[str]) -> str:
        """Generate text describing data sources"""
        if not data_sources:
            return "Data sources: Not specified"
        
        return "Data sources: " + ", ".join(data_sources)
    
    def generate_assumptions_text(self, assumptions: List[str]) -> str:
        """Generate text describing key assumptions"""
        if not assumptions:
            return "No specific assumptions"
        
        return "Key assumptions:\n" + "\n".join(f"- {assumption}" for assumption in assumptions)
