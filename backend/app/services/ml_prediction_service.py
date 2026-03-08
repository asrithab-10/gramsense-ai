"""
ML Prediction Service

Handles predictions from SageMaker endpoints for all ML models:
- Crop yield predictor (Random Forest)
- Water consumption predictor (Physics-informed NN)
- Income predictor (Ensemble)

This service provides a unified interface for making predictions and handles:
- Feature preparation
- SageMaker endpoint invocation
- Response parsing
- Error handling and retries
- Confidence score calculation
"""

import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

import boto3
import numpy as np
from botocore.exceptions import ClientError

from app.core.config import settings
from app.core.errors import PredictionError

logger = logging.getLogger(__name__)


class MLPredictionService:
    """Service for ML model predictions via SageMaker endpoints"""
    
    def __init__(self):
        self.sagemaker_runtime = boto3.client(
            'sagemaker-runtime',
            region_name=settings.AWS_REGION
        )
        
        # Endpoint names from environment
        self.yield_endpoint = settings.SAGEMAKER_YIELD_ENDPOINT
        self.water_endpoint = settings.SAGEMAKER_WATER_ENDPOINT
        self.income_endpoint = settings.SAGEMAKER_INCOME_ENDPOINT
    
    def predict_yield(
        self,
        crop_type: str,
        season: str,
        soil_properties: Dict[str, float],
        weather_data: Dict[str, float],
        management: Dict[str, Any],
        historical_yield: float,
        planting_day: int
    ) -> Dict[str, Any]:
        """
        Predict crop yield using Random Forest model
        
        Args:
            crop_type: Crop name (rice, wheat, sugarcane, etc.)
            season: Season (kharif or rabi)
            soil_properties: Dict with pH, organic_carbon, sand, silt, clay
            weather_data: Dict with rainfall_mm, avg_temperature_c, rainfall_cv
            management: Dict with irrigation_available, fertilizer_kg_per_ha
            historical_yield: 3-year average yield for this crop
            planting_day: Day of year for planting (1-365)
        
        Returns:
            Dict with predicted yield, confidence score, and metadata
        """
        try:
            # Prepare features
            features = {
                'crop_type': crop_type,
                'season': season,
                'soil_ph': soil_properties['ph'],
                'soil_organic_carbon': soil_properties['organic_carbon'],
                'soil_sand': soil_properties['sand'],
                'soil_silt': soil_properties['silt'],
                'soil_clay': soil_properties['clay'],
                'rainfall_mm': weather_data['rainfall_mm'],
                'avg_temperature_c': weather_data['avg_temperature_c'],
                'rainfall_cv': weather_data['rainfall_cv'],
                'irrigation_available': int(management['irrigation_available']),
                'fertilizer_kg_per_ha': management['fertilizer_kg_per_ha'],
                'historical_yield_3yr': historical_yield,
                'planting_day_of_year': planting_day
            }
            
            logger.info(f"Predicting yield for {crop_type} in {season} season")
            
            # Invoke SageMaker endpoint
            response = self._invoke_endpoint(
                endpoint_name=self.yield_endpoint,
                payload=features
            )
            
            # Parse response
            prediction = response['prediction']
            
            # Calculate confidence score (from ensemble variance if available)
            confidence = response.get('confidence', 75.0)  # Default confidence
            
            result = {
                'predicted_yield_tons_per_ha': float(prediction),
                'confidence_score': float(confidence),
                'model_version': response.get('model_version', 'v1.0'),
                'prediction_timestamp': datetime.utcnow().isoformat(),
                'features_used': features
            }
            
            logger.info(f"Yield prediction: {prediction:.2f} tons/ha (confidence: {confidence:.1f}%)")
            
            return result
            
        except Exception as e:
            logger.error(f"Yield prediction failed: {str(e)}")
            raise PredictionError(f"Failed to predict yield: {str(e)}")
    
    def predict_water_consumption(
        self,
        crop_type: str,
        area_hectares: float,
        growth_stage: str,
        weather_data: Dict[str, float],
        soil_properties: Dict[str, float],
        irrigation_method: str,
        irrigation_efficiency: float
    ) -> Dict[str, Any]:
        """
        Predict water consumption using physics-informed neural network
        
        Args:
            crop_type: Crop name
            area_hectares: Cultivated area
            growth_stage: Growth stage (initial, development, mid, late)
            weather_data: Dict with temperature, humidity, wind_speed, solar_radiation
            soil_properties: Dict with field_capacity, wilting_point
            irrigation_method: Method (flood, drip, sprinkler)
            irrigation_efficiency: Efficiency percentage (0-100)
        
        Returns:
            Dict with predicted water consumption in million liters
        """
        try:
            features = {
                'crop_type': crop_type,
                'area_hectares': area_hectares,
                'growth_stage': growth_stage,
                'temperature_c': weather_data['temperature_c'],
                'humidity_percent': weather_data['humidity_percent'],
                'wind_speed_ms': weather_data['wind_speed_ms'],
                'solar_radiation_mj': weather_data['solar_radiation_mj'],
                'field_capacity': soil_properties['field_capacity'],
                'wilting_point': soil_properties['wilting_point'],
                'irrigation_method': irrigation_method,
                'irrigation_efficiency': irrigation_efficiency
            }
            
            logger.info(f"Predicting water consumption for {area_hectares} ha of {crop_type}")
            
            # Invoke SageMaker endpoint
            response = self._invoke_endpoint(
                endpoint_name=self.water_endpoint,
                payload=features
            )
            
            prediction = response['prediction']
            confidence = response.get('confidence', 70.0)
            
            result = {
                'predicted_water_consumption_ml': float(prediction),
                'confidence_score': float(confidence),
                'model_version': response.get('model_version', 'v1.0'),
                'prediction_timestamp': datetime.utcnow().isoformat(),
                'features_used': features
            }
            
            logger.info(f"Water prediction: {prediction:.2f} ML (confidence: {confidence:.1f}%)")
            
            return result
            
        except Exception as e:
            logger.error(f"Water prediction failed: {str(e)}")
            raise PredictionError(f"Failed to predict water consumption: {str(e)}")
    
    def predict_income(
        self,
        crop_type: str,
        predicted_yield: float,
        area_hectares: float,
        current_price: float,
        price_trend_3yr: List[float],
        village_total_production: float,
        transportation_cost: float
    ) -> Dict[str, Any]:
        """
        Predict gross income using ensemble model
        
        Args:
            crop_type: Crop name
            predicted_yield: Predicted yield in tons/ha
            area_hectares: Cultivated area
            current_price: Current market price (INR/ton)
            price_trend_3yr: 3-year price history
            village_total_production: Total village production (tons)
            transportation_cost: Cost to nearest mandi (INR/ton)
        
        Returns:
            Dict with predicted income in lakhs INR
        """
        try:
            features = {
                'crop_type': crop_type,
                'predicted_yield': predicted_yield,
                'area_hectares': area_hectares,
                'current_price': current_price,
                'price_mean_3yr': float(np.mean(price_trend_3yr)),
                'price_std_3yr': float(np.std(price_trend_3yr)),
                'village_total_production': village_total_production,
                'transportation_cost': transportation_cost
            }
            
            logger.info(f"Predicting income for {area_hectares} ha of {crop_type}")
            
            # Invoke SageMaker endpoint
            response = self._invoke_endpoint(
                endpoint_name=self.income_endpoint,
                payload=features
            )
            
            prediction = response['prediction']
            confidence = response.get('confidence', 65.0)
            
            result = {
                'predicted_income_lakhs': float(prediction),
                'confidence_score': float(confidence),
                'model_version': response.get('model_version', 'v1.0'),
                'prediction_timestamp': datetime.utcnow().isoformat(),
                'features_used': features
            }
            
            logger.info(f"Income prediction: {prediction:.2f} lakhs (confidence: {confidence:.1f}%)")
            
            return result
            
        except Exception as e:
            logger.error(f"Income prediction failed: {str(e)}")
            raise PredictionError(f"Failed to predict income: {str(e)}")
    
    def _invoke_endpoint(
        self,
        endpoint_name: str,
        payload: Dict[str, Any],
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Invoke SageMaker endpoint with retry logic
        
        Args:
            endpoint_name: SageMaker endpoint name
            payload: Input features as dictionary
            max_retries: Maximum number of retry attempts
        
        Returns:
            Parsed response from endpoint
        """
        if not endpoint_name:
            raise PredictionError(f"Endpoint not configured")
        
        for attempt in range(max_retries):
            try:
                # Convert payload to JSON
                body = json.dumps(payload)
                
                # Invoke endpoint
                response = self.sagemaker_runtime.invoke_endpoint(
                    EndpointName=endpoint_name,
                    ContentType='application/json',
                    Body=body
                )
                
                # Parse response
                result = json.loads(response['Body'].read().decode())
                
                return result
                
            except ClientError as e:
                error_code = e.response['Error']['Code']
                
                if error_code == 'ModelError':
                    logger.error(f"Model error on attempt {attempt + 1}: {str(e)}")
                    if attempt < max_retries - 1:
                        continue
                    raise PredictionError(f"Model error: {str(e)}")
                
                elif error_code == 'ValidationError':
                    logger.error(f"Validation error: {str(e)}")
                    raise PredictionError(f"Invalid input: {str(e)}")
                
                else:
                    logger.error(f"SageMaker error: {str(e)}")
                    if attempt < max_retries - 1:
                        continue
                    raise PredictionError(f"Prediction service error: {str(e)}")
            
            except Exception as e:
                logger.error(f"Unexpected error on attempt {attempt + 1}: {str(e)}")
                if attempt < max_retries - 1:
                    continue
                raise PredictionError(f"Prediction failed: {str(e)}")
        
        raise PredictionError(f"Failed after {max_retries} attempts")
    
    def get_endpoint_status(self, endpoint_name: str) -> Dict[str, Any]:
        """Get SageMaker endpoint status"""
        try:
            sagemaker_client = boto3.client('sagemaker', region_name=settings.AWS_REGION)
            
            response = sagemaker_client.describe_endpoint(EndpointName=endpoint_name)
            
            return {
                'endpoint_name': endpoint_name,
                'status': response['EndpointStatus'],
                'creation_time': response['CreationTime'].isoformat(),
                'last_modified_time': response['LastModifiedTime'].isoformat(),
                'instance_type': response['ProductionVariants'][0]['InstanceType'],
                'current_instance_count': response['ProductionVariants'][0]['CurrentInstanceCount']
            }
            
        except ClientError as e:
            logger.error(f"Failed to get endpoint status: {str(e)}")
            return {
                'endpoint_name': endpoint_name,
                'status': 'Unknown',
                'error': str(e)
            }


# Singleton instance
ml_prediction_service = MLPredictionService()
