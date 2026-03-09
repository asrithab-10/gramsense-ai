"""
Scenario Simulation Service

Orchestrates the complete scenario simulation workflow:
1. Fetch village data
2. Call ML prediction models (yield, water, income)
3. Run livelihood impact model
4. Calculate water budget and sustainability
5. Run constraint validator
6. Generate explanations

This service can run in two modes:
- LOCAL: Uses mock predictions for development/testing
- AWS: Calls real SageMaker endpoints (requires AWS credentials)

Requirements: 1.1, 1.2, 2.1, 3.1
"""

import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import random
import numpy as np
import joblib
import os

from app.services.water_budget_service import WaterBudgetCalculator
from app.services.livelihood_impact_service import LivelihoodImpactModel
from app.services.constraint_validator import ConstraintValidator
from app.services.weather_service import WeatherService
from app.services.price_service import PriceService

logger = logging.getLogger(__name__)


@dataclass
class CropPrediction:
    """Prediction results for a single crop"""
    crop_id: str
    crop_name: str
    area_hectares: float
    predicted_yield_tons: float
    predicted_water_ml: float
    predicted_income_lakhs: float
    labor_person_days: float
    confidence_yield: float
    confidence_water: float
    confidence_income: float


@dataclass
class SimulationResult:
    """Complete simulation results for a scenario"""
    # Crop-level predictions
    crop_predictions: List[CropPrediction]
    
    # Aggregate predictions
    total_water_consumption_ml: float
    water_budget_ml: float
    water_sustainability_score: float
    is_water_warning: bool
    water_warning_message: Optional[str]
    
    projected_village_income_lakhs: float
    expected_yields: Dict[str, float]  # {crop_name: yield_tons}
    
    # Livelihood impacts
    livelihood_impacts: Dict[str, float]  # {category: income_change_pct}
    gini_coefficient: float
    
    # Constraint validation
    constraint_violations: List[str]
    constraint_warnings: List[str]
    is_valid: bool
    
    # Explanations
    explanation_text: str
    top_factors: List[Dict[str, any]]
    
    # Confidence scores
    confidence_scores: Dict[str, float]
    
    # Metadata
    data_sources: List[Dict[str, str]]
    model_versions: Dict[str, str]


class ScenarioSimulationService:
    """
    Orchestrates scenario simulation workflow
    
    Can operate in LOCAL mode (mock predictions) or AWS mode (real SageMaker)
    """
    
    def __init__(self, mode: str = "LOCAL"):
        """
        Initialize simulation service
        
        Args:
            mode: "LOCAL" for mock predictions or local ML models, "AWS" for real SageMaker calls
        """
        self.mode = mode
        # Services will be initialized per-request with appropriate parameters
        self.constraint_validator = ConstraintValidator()
        
        # Initialize real-time data services
        self.weather_service = WeatherService()
        self.price_service = PriceService(api_key="579b464db66ec23bdd000001afd069eccc7b42f458f8705724d41cf0")
        
        # Load local ML models if available
        self.models_loaded = False
        if mode == "LOCAL":
            self._load_local_models()
        
        logger.info(f"Initialized ScenarioSimulationService in {mode} mode")
    
    def _load_local_models(self):
        """Load trained ML models from disk"""
        try:
            model_base_dir = 'backend/ml/models'
            
            # Load yield model
            yield_dir = f'{model_base_dir}/yield_predictor'
            self.yield_model = joblib.load(f'{yield_dir}/yield_model.joblib')
            self.yield_encoders = joblib.load(f'{yield_dir}/label_encoders.joblib')
            self.yield_features = joblib.load(f'{yield_dir}/feature_names.joblib')
            
            # Load water model
            water_dir = f'{model_base_dir}/water_predictor'
            self.water_model = joblib.load(f'{water_dir}/water_model.joblib')
            self.water_encoders = joblib.load(f'{water_dir}/label_encoders.joblib')
            self.water_features = joblib.load(f'{water_dir}/feature_names.joblib')
            
            # Load income model
            income_dir = f'{model_base_dir}/income_predictor'
            self.income_model = joblib.load(f'{income_dir}/income_model.joblib')
            self.income_encoders = joblib.load(f'{income_dir}/label_encoders.joblib')
            self.income_features = joblib.load(f'{income_dir}/feature_names.joblib')
            
            self.models_loaded = True
            logger.info("✅ Successfully loaded all ML models")
            
        except Exception as e:
            logger.warning(f"Could not load ML models: {e}. Will use mock predictions.")
            self.models_loaded = False
    
    async def simulate_scenario(
        self,
        village_data: Dict,
        crop_allocations: List[Dict],
        season: str,
        year: int
    ) -> SimulationResult:
        """
        Run complete scenario simulation
        
        Args:
            village_data: Village information (area, soil, demographics, etc.)
            crop_allocations: List of {crop_id, crop_name, area_hectares}
            season: "kharif" or "rabi"
            year: Year of scenario
        
        Returns:
            SimulationResult with all predictions and validations
        """
        logger.info(f"Starting scenario simulation for village {village_data.get('id')}")
        
        # Step 1: Get ML predictions for each crop
        crop_predictions = await self._predict_crops(
            village_data, crop_allocations, season, year
        )
        
        # Step 2: Calculate water budget and sustainability
        # Pass season and year for real weather data
        village_data_with_season = {**village_data, "season": season, "year": year}
        water_results = await self._calculate_water_sustainability(
            village_data_with_season, crop_predictions
        )
        
        # Step 3: Run livelihood impact model
        livelihood_results = await self._calculate_livelihood_impacts(
            village_data, crop_predictions
        )
        
        # Step 4: Validate constraints
        validation_results = await self._validate_constraints(
            water_results, livelihood_results, crop_predictions
        )
        
        # Step 5: Generate explanations
        explanations = await self._generate_explanations(
            crop_predictions, water_results, livelihood_results, village_data
        )
        
        # Step 6: Compile results
        result = SimulationResult(
            crop_predictions=crop_predictions,
            total_water_consumption_ml=water_results["total_consumption"],
            water_budget_ml=water_results["budget"],
            water_sustainability_score=water_results["sustainability_score"],
            is_water_warning=water_results["is_warning"],
            water_warning_message=water_results.get("warning_message"),
            projected_village_income_lakhs=sum(cp.predicted_income_lakhs for cp in crop_predictions),
            expected_yields={cp.crop_name: cp.predicted_yield_tons for cp in crop_predictions},
            livelihood_impacts=livelihood_results["impacts"],
            gini_coefficient=livelihood_results["gini"],
            constraint_violations=validation_results["violations"],
            constraint_warnings=validation_results["warnings"],
            is_valid=validation_results["is_valid"],
            explanation_text=explanations["text"],
            top_factors=explanations["factors"],
            confidence_scores=explanations["confidence"],
            data_sources=self._get_data_sources(),
            model_versions=self._get_model_versions()
        )
        
        # Add calculated metrics to result for storage
        result.crop_diversity_index = explanations["crop_diversity_index"]
        result.labor_demand_score = explanations["labor_demand_score"]
        result.water_availability_score = explanations["water_availability_score"]
        
        logger.info(f"Simulation complete. Valid: {result.is_valid}, "
                   f"Income: ₹{result.projected_village_income_lakhs:.2f}L, "
                   f"Water: {result.water_sustainability_score:.2%}")
        
        return result

    
    async def _predict_crops(
        self,
        village_data: Dict,
        crop_allocations: List[Dict],
        season: str,
        year: int
    ) -> List[CropPrediction]:
        """Get ML predictions for all crops"""
        
        if self.mode == "LOCAL":
            if self.models_loaded:
                return await self._predict_crops_with_models(village_data, crop_allocations, season, year)
            else:
                return await self._predict_crops_local(village_data, crop_allocations, season)
        else:
            return await self._predict_crops_aws(village_data, crop_allocations, season, year)
    
    async def _predict_crops_with_models(
        self,
        village_data: Dict,
        crop_allocations: List[Dict],
        season: str,
        year: int
    ) -> List[CropPrediction]:
        """Use real ML models with real-time data for predictions"""
        
        district = village_data.get("district", "Guntur")
        state = village_data.get("state", "Andhra Pradesh")
        
        # Fetch real-time weather data for the season
        logger.info(f"Fetching weather data for {district}, {season} {year}")
        weather_data = await self.weather_service.get_weather_for_prediction(
            district=district,
            season=season,
            year=year
        )
        
        predictions = []
        
        for alloc in crop_allocations:
            crop_name = alloc["crop_name"]
            crop_type = crop_name.upper()  # Standardize crop name
            area = alloc["area_hectares"]
            
            # Fetch real-time price data
            logger.info(f"Fetching price data for {crop_name} in {state}")
            price_data = await self.price_service.get_current_price(
                crop=crop_type,
                state=state
            )
            
            # Prepare features for each model
            # Common features
            common_features = {
                'crop_type': crop_type,
                'season': season.lower(),  # Lowercase for encoding (models trained with lowercase)
                'rainfall_mm': weather_data['rainfall_mm'],
                'temp_max_c': weather_data['temp_max_c'],
                'temp_min_c': weather_data['temp_min_c'],
                'temp_avg_c': weather_data['avg_temperature_c'],
                'wind_speed_ms': weather_data.get('wind_speed_ms', 2.0),
                'humidity_pct': weather_data.get('humidity_pct', 65.0),
                'solar_radiation_mj_m2': weather_data.get('solar_radiation_mj_m2', 18.0),
            }
            
            # Get soil and village data (use defaults if not available)
            soil_features = {
                'ph': village_data.get('soil_ph', 7.0),
                'organic_carbon_pct': village_data.get('soil_organic_carbon', 0.5),
                'nitrogen_kg_ha': village_data.get('soil_nitrogen', 250.0),
                'phosphorus_kg_ha': village_data.get('soil_phosphorus', 25.0),
                'potassium_kg_ha': village_data.get('soil_potassium', 150.0),
            }
            
            # Calculate derived features
            temp_range = common_features['temp_max_c'] - common_features['temp_min_c']
            
            # Estimate ET using Hargreaves equation (simplified)
            et_mm = 0.0023 * (common_features['temp_avg_c'] + 17.8) * (temp_range ** 0.5) * 30  # Monthly ET
            
            # Predict yield
            yield_features = self._prepare_yield_features(
                common_features, soil_features, village_data, et_mm
            )
            predicted_yield_per_ha = self.yield_model.predict([yield_features])[0]
            predicted_yield_tons = predicted_yield_per_ha * area
            
            # Predict water consumption
            water_features = self._prepare_water_features(
                common_features, soil_features, et_mm, area
            )
            predicted_water_ml = self.water_model.predict([water_features])[0]
            
            # Predict income
            income_features = self._prepare_income_features(
                common_features, price_data, predicted_yield_per_ha, village_data
            )
            predicted_gross_income_per_ha = self.income_model.predict([income_features])[0]
            
            # Apply production cost deduction to get net income
            # The ML model predicts gross income (revenue from sales)
            # We apply realistic cost ratios to estimate net income
            # Production costs vary by crop (seeds, fertilizer, irrigation, labor, etc.)
            # Typical cost ratios: 35-50% of gross revenue for most crops
            crop_cost_ratios = {
                'RICE': 0.45,      # 45% costs (labor-intensive, irrigation)
                'WHEAT': 0.40,     # 40% costs (moderate inputs)
                'MAIZE': 0.35,     # 35% costs (lower input costs)
                'COTTON': 0.50,    # 50% costs (high pesticide, labor)
                'SUGARCANE': 0.50, # 50% costs (high input costs)
                'SOYBEAN': 0.35,   # 35% costs (nitrogen-fixing, lower fertilizer)
                'PULSES': 0.35,    # 35% costs (nitrogen-fixing)
            }
            cost_ratio = crop_cost_ratios.get(crop_type, 0.40)  # Default 40%
            
            # Net income = Gross income - Production costs
            # Only apply cost deduction if gross income is positive
            if predicted_gross_income_per_ha > 0:
                predicted_net_income_per_ha = predicted_gross_income_per_ha * (1 - cost_ratio)
            else:
                # If model predicts loss/negative, keep it as is (already accounts for costs)
                predicted_net_income_per_ha = predicted_gross_income_per_ha
            
            predicted_income_lakhs = predicted_net_income_per_ha * area
            
            logger.info(f"{crop_name}: Gross ₹{predicted_gross_income_per_ha * area:.2f}L total, "
                       f"Cost ratio {cost_ratio:.0%}, Net ₹{predicted_income_lakhs:.2f}L")
            
            # Estimate labor (simplified)
            labor_intensity = {
                'RICE': 120, 'WHEAT': 60, 'MAIZE': 50, 'COTTON': 150,
                'SUGARCANE': 200, 'SOYBEAN': 40, 'PULSES': 45
            }
            labor_per_ha = labor_intensity.get(crop_type, 80)
            labor_person_days = labor_per_ha * area
            
            prediction = CropPrediction(
                crop_id=alloc["crop_id"],
                crop_name=crop_name,
                area_hectares=area,
                predicted_yield_tons=max(0, predicted_yield_tons),
                predicted_water_ml=max(0, predicted_water_ml),
                predicted_income_lakhs=predicted_income_lakhs,  # Net income after costs
                labor_person_days=labor_person_days,
                confidence_yield=85.0,  # From model metrics
                confidence_water=89.0,
                confidence_income=92.0
            )
            
            predictions.append(prediction)
            
            logger.info(f"Predicted for {crop_name}: yield={predicted_yield_tons:.1f}t, "
                       f"water={predicted_water_ml:.1f}ML, net_income=₹{predicted_income_lakhs:.2f}L")
        
        return predictions
    
    def _prepare_yield_features(self, common_features, soil_features, village_data, et_mm):
        """Prepare feature vector for yield model"""
        # Based on train_yield_model.py feature list
        features = []
        feature_dict = {}
        
        # Encode categorical - check if season encoder expects lowercase or uppercase
        crop_type = common_features['crop_type']
        season = common_features['season']
        
        # Handle season encoding (yield model uses lowercase)
        if 'season' in self.yield_encoders:
            season_classes = self.yield_encoders['season'].classes_
            if season_classes[0].islower():
                season = season.lower()
            else:
                season = season.upper()
        
        crop_encoded = self.yield_encoders['crop_type'].transform([crop_type])[0]
        season_encoded = self.yield_encoders['season'].transform([season])[0]
        
        feature_dict['crop_type_encoded'] = crop_encoded
        feature_dict['season_encoded'] = season_encoded
        
        # Weather features
        feature_dict.update({
            'rainfall_mm': common_features['rainfall_mm'],
            'temp_max_c': common_features['temp_max_c'],
            'temp_min_c': common_features['temp_min_c'],
            'temp_avg_c': common_features['temp_avg_c'],
            'wind_speed_ms': common_features['wind_speed_ms'],
            'humidity_pct': common_features['humidity_pct'],
            'solar_radiation_mj_m2': common_features['solar_radiation_mj_m2'],
        })
        
        # Soil features
        feature_dict.update(soil_features)
        
        # Derived features
        feature_dict['evapotranspiration_mm'] = et_mm
        feature_dict['temp_range_c'] = common_features['temp_max_c'] - common_features['temp_min_c']
        
        # Village features (use defaults if not available)
        feature_dict['total_markets'] = village_data.get('total_markets', 10)
        feature_dict['cultivated_area_ha'] = village_data.get('cultivated_area_hectares', 100)
        
        # Build feature vector in correct order
        for feat_name in self.yield_features:
            features.append(feature_dict.get(feat_name, 0))
        
        return features
    
    def _prepare_water_features(self, common_features, soil_features, et_mm, area):
        """Prepare feature vector for water model"""
        features = []
        feature_dict = {}
        
        # Encode categorical - check if season encoder expects lowercase or uppercase
        crop_type = common_features['crop_type']
        season = common_features['season']
        
        # Handle season encoding (water model uses uppercase)
        if 'season' in self.water_encoders:
            season_classes = self.water_encoders['season'].classes_
            if season_classes[0].islower():
                season = season.lower()
            else:
                season = season.upper()
        
        crop_encoded = self.water_encoders['crop_type'].transform([crop_type])[0]
        season_encoded = self.water_encoders['season'].transform([season])[0]
        
        feature_dict['crop_type_encoded'] = crop_encoded
        feature_dict['season_encoded'] = season_encoded
        
        # Weather features
        feature_dict.update({
            'rainfall_mm': common_features['rainfall_mm'],
            'temp_max_c': common_features['temp_max_c'],
            'temp_min_c': common_features['temp_min_c'],
            'temp_avg_c': common_features['temp_avg_c'],
            'wind_speed_ms': common_features['wind_speed_ms'],
            'humidity_pct': common_features['humidity_pct'],
            'solar_radiation_mj_m2': common_features['solar_radiation_mj_m2'],
        })
        
        # Soil features
        feature_dict.update(soil_features)
        
        # Derived features
        feature_dict['evapotranspiration_mm'] = et_mm
        feature_dict['temp_range_c'] = common_features['temp_max_c'] - common_features['temp_min_c']
        feature_dict['irrigation_requirement_mm'] = max(0, et_mm - common_features['rainfall_mm'])
        
        # Area
        feature_dict['area_ha'] = area
        
        # Build feature vector in correct order
        for feat_name in self.water_features:
            features.append(feature_dict.get(feat_name, 0))
        
        return features
    
    def _prepare_income_features(self, common_features, price_data, yield_per_ha, village_data):
        """Prepare feature vector for income model"""
        features = []
        feature_dict = {}
        
        # Encode categorical
        crop_encoded = self.income_encoders['crop_type'].transform([common_features['crop_type']])[0]
        
        feature_dict['crop_type_encoded'] = crop_encoded
        
        # Price features (convert from ₹/quintal to ₹/ton)
        modal_price_ton = price_data.price_inr_per_quintal * 10  # 1 ton = 10 quintals
        
        feature_dict.update({
            'modal_price_rs_quintal': price_data.price_inr_per_quintal,
            'min_price_rs_quintal': price_data.min_price if price_data.min_price else price_data.price_inr_per_quintal,
            'max_price_rs_quintal': price_data.max_price if price_data.max_price else price_data.price_inr_per_quintal,
            'price_volatility': ((price_data.max_price - price_data.min_price) / price_data.price_inr_per_quintal) if (price_data.max_price and price_data.min_price and price_data.price_inr_per_quintal > 0) else 0,
        })
        
        # Encode crop stability (assume stable for now)
        if 'crop_stability' in self.income_encoders:
            stability_encoded = self.income_encoders['crop_stability'].transform(['stable'])[0]
            feature_dict['crop_stability_encoded'] = stability_encoded
        
        # Production features
        feature_dict['yield_tons_per_ha'] = yield_per_ha
        
        # Market access (use defaults if not available)
        feature_dict['total_markets'] = village_data.get('total_markets', 10)
        feature_dict['distance_to_mandi_km'] = village_data.get('distance_to_mandi_km', 5.0)
        
        # Wage features (use defaults - state average)
        feature_dict['male_wage_rs_day'] = village_data.get('male_wage_rs_day', 300.0)
        feature_dict['female_wage_rs_day'] = village_data.get('female_wage_rs_day', 200.0)
        feature_dict['avg_wage_rs_day'] = (feature_dict['male_wage_rs_day'] + feature_dict['female_wage_rs_day']) / 2
        
        # Build feature vector in correct order
        for feat_name in self.income_features:
            features.append(feature_dict.get(feat_name, 0))
        
        return features
    
    async def _predict_crops_local(
        self,
        village_data: Dict,
        crop_allocations: List[Dict],
        season: str
    ) -> List[CropPrediction]:
        """Mock predictions for local development (fallback when models not loaded)"""
        
        # Mock crop characteristics (tons/ha, ML/ha, lakhs/ha GROSS income, person-days/ha)
        # Note: Income values are GROSS revenue, we'll apply cost deduction below
        crop_params = {
            "rice": (3.5, 12.0, 0.90, 120),      # Gross: 0.90 L/ha
            "wheat": (4.0, 5.0, 0.70, 60),       # Gross: 0.70 L/ha
            "maize": (5.0, 4.5, 0.60, 50),       # Gross: 0.60 L/ha
            "cotton": (2.0, 8.0, 1.20, 150),     # Gross: 1.20 L/ha
            "sugarcane": (70.0, 25.0, 2.40, 200),# Gross: 2.40 L/ha
            "soybean": (2.5, 4.0, 0.80, 40),     # Gross: 0.80 L/ha
            "pulses": (1.5, 3.5, 1.00, 45),      # Gross: 1.00 L/ha
        }
        
        # Cost ratios for net income calculation
        crop_cost_ratios = {
            "rice": 0.45,
            "wheat": 0.40,
            "maize": 0.35,
            "cotton": 0.50,
            "sugarcane": 0.50,
            "soybean": 0.35,
            "pulses": 0.35,
        }
        
        predictions = []
        
        for alloc in crop_allocations:
            crop_name = alloc["crop_name"].lower()
            area = alloc["area_hectares"]
            
            # Get base parameters or use defaults
            base_yield, base_water, base_gross_income, base_labor = crop_params.get(
                crop_name, (3.0, 6.0, 0.80, 80)
            )
            
            # Get cost ratio
            cost_ratio = crop_cost_ratios.get(crop_name, 0.40)
            
            # Calculate net income
            base_net_income = base_gross_income * (1 - cost_ratio)
            
            # Add some randomness (±10%)
            variation = random.uniform(0.9, 1.1)
            
            prediction = CropPrediction(
                crop_id=alloc["crop_id"],
                crop_name=alloc["crop_name"],
                area_hectares=area,
                predicted_yield_tons=base_yield * area * variation,
                predicted_water_ml=base_water * area * variation,
                predicted_income_lakhs=base_net_income * area * variation,  # NET income
                labor_person_days=base_labor * area,
                confidence_yield=random.uniform(75, 90),
                confidence_water=random.uniform(80, 92),
                confidence_income=random.uniform(70, 85)
            )
            
            predictions.append(prediction)
            
            logger.debug(f"Mock prediction for {crop_name}: "
                        f"yield={prediction.predicted_yield_tons:.1f}t, "
                        f"water={prediction.predicted_water_ml:.1f}ML, "
                        f"net_income=₹{prediction.predicted_income_lakhs:.2f}L")
        
        return predictions
    
    async def _predict_crops_aws(
        self,
        village_data: Dict,
        crop_allocations: List[Dict],
        season: str,
        year: int
    ) -> List[CropPrediction]:
        """Call real SageMaker endpoints for predictions"""
        # TODO: Implement SageMaker calls when AWS credentials are available
        # This would call:
        # - Yield predictor endpoint
        # - Water consumption endpoint
        # - Income predictor endpoint
        # - SHAP explainability endpoint
        
        raise NotImplementedError("AWS mode requires SageMaker endpoints to be deployed")
    
    async def _calculate_water_sustainability(
        self,
        village_data: Dict,
        crop_predictions: List[CropPrediction]
    ) -> Dict:
        """Calculate water budget and sustainability using real weather data"""
        
        total_consumption = sum(cp.predicted_water_ml for cp in crop_predictions)
        
        # Get real weather data for the district and season
        district = village_data.get("district", "Guntur")
        season = village_data.get("season", "kharif")
        year = village_data.get("year", 2024)
        
        try:
            # Fetch actual rainfall data for the season
            logger.info(f"Fetching weather data for water budget: {district}, {season} {year}")
            weather_data = await self.weather_service.get_weather_for_prediction(
                district=district,
                season=season,
                year=year
            )
            actual_rainfall_mm = weather_data['rainfall_mm']
            logger.info(f"Actual seasonal rainfall: {actual_rainfall_mm:.1f}mm")
        except Exception as e:
            logger.warning(f"Could not fetch weather data, using estimate: {e}")
            # Fallback to estimate
            groundwater_depth = village_data.get("current_groundwater_depth_m", 15.0)
            actual_rainfall_mm = 650 - (groundwater_depth * 10)
            actual_rainfall_mm = max(300, min(700, actual_rainfall_mm))
        
        # Calculate water budget based on ACTUAL CROP AREA
        crop_area = sum(cp.area_hectares for cp in crop_predictions)
        groundwater_depth = village_data.get("current_groundwater_depth_m", 15.0)
        
        # Convert rainfall to ML for crop area
        # 1mm over 1 hectare = 10 cubic meters = 0.01 ML
        rainfall_ml = (actual_rainfall_mm / 1000) * crop_area * 10  # ML
        
        # Effective rainfall (60% is usable for crops through rainfall + irrigation)
        # This accounts for: direct rainfall on crops + stored water + irrigation efficiency
        effective_rainfall_ml = rainfall_ml * 0.6
        
        # Groundwater contribution (decreases significantly with depth)
        # Shallow groundwater (<15m) provides more, deep groundwater (>25m) provides less
        if groundwater_depth < 15:
            groundwater_factor = 0.8  # 80% additional from groundwater (good access)
        elif groundwater_depth < 20:
            groundwater_factor = 0.5  # 50% additional (moderate access)
        elif groundwater_depth < 25:
            groundwater_factor = 0.3  # 30% additional (limited access)
        else:
            groundwater_factor = 0.15  # 15% additional (very deep, expensive to pump)
        
        groundwater_ml = effective_rainfall_ml * groundwater_factor
        
        # Total sustainable water budget
        budget_ml = effective_rainfall_ml + groundwater_ml
        
        logger.info(f"Water budget calculation: rainfall={actual_rainfall_mm:.1f}mm, "
                   f"effective_rainfall={effective_rainfall_ml:.1f}ML, "
                   f"groundwater={groundwater_ml:.1f}ML, "
                   f"total_budget={budget_ml:.1f}ML, "
                   f"consumption={total_consumption:.1f}ML")
        
        # Calculate sustainability score (0-1 scale) - strict scoring
        if total_consumption == 0:
            sustainability_score = 1.0
        else:
            # Score decreases as consumption approaches budget
            usage_ratio = total_consumption / budget_ml
            if usage_ratio <= 0.5:
                sustainability_score = 1.0  # Excellent - using ≤50%
            elif usage_ratio <= 0.65:
                sustainability_score = 0.95 - (usage_ratio - 0.5) * 2  # 0.95 to 0.65
            elif usage_ratio <= 0.8:
                sustainability_score = 0.65 - (usage_ratio - 0.65) * 2  # 0.65 to 0.35
            elif usage_ratio <= 0.95:
                sustainability_score = 0.35 - (usage_ratio - 0.8) * 1.5  # 0.35 to 0.125
            elif usage_ratio <= 1.0:
                sustainability_score = 0.125 - (usage_ratio - 0.95) * 2  # 0.125 to 0.025
            else:
                # Over budget - score drops to near zero
                sustainability_score = max(0.0, 0.025 - (usage_ratio - 1.0) * 0.1)
        
        is_warning = total_consumption > budget_ml * 0.8  # Warning at 80% usage
        warning_message = None
        
        if total_consumption > budget_ml:
            excess_pct = ((total_consumption / budget_ml) - 1) * 100
            warning_message = f"⚠️ Water consumption exceeds sustainable budget by {excess_pct:.1f}%. Consider reducing water-intensive crops."
        elif total_consumption > budget_ml * 0.8:
            warning_message = f"⚠️ Water usage is at {(total_consumption/budget_ml)*100:.0f}% of budget. Monitor carefully."
        
        return {
            "total_consumption": total_consumption,
            "budget": budget_ml,
            "sustainability_score": sustainability_score,
            "is_warning": is_warning,
            "warning_message": warning_message
        }
    
    async def _calculate_livelihood_impacts(
        self,
        village_data: Dict,
        crop_predictions: List[CropPrediction]
    ) -> Dict:
        """Calculate livelihood impacts using agent-based model"""
        
        # Prepare crop allocations for livelihood model
        crop_allocations = [
            {
                "crop_type": cp.crop_name.lower(),
                "area_hectares": cp.area_hectares
            }
            for cp in crop_predictions
        ]
        
        # Prepare predicted yields and incomes (per hectare)
        predicted_yields = {}
        predicted_incomes = {}
        
        for cp in crop_predictions:
            crop_key = cp.crop_name.lower()
            predicted_yields[crop_key] = cp.predicted_yield_tons / cp.area_hectares if cp.area_hectares > 0 else 0
            predicted_incomes[crop_key] = cp.predicted_income_lakhs / cp.area_hectares if cp.area_hectares > 0 else 0
        
        # Initialize livelihood model with village area
        village_area = village_data.get("total_area_hectares", 100)
        livelihood_model = LivelihoodImpactModel(village_area_hectares=village_area)
        
        # Calculate impacts
        impacts = livelihood_model.calculate_impacts(
            crop_allocations=crop_allocations,
            predicted_yields=predicted_yields,
            predicted_incomes=predicted_incomes
        )
        
        # Extract income values for display (use total income, not change %)
        # Since we don't have a baseline, showing absolute income is more meaningful
        income_changes = {
            "marginal_farmers": impacts["marginal_farmers"]["total_income_lakhs"],
            "landless_laborers": impacts["landless_laborers"]["total_income_lakhs"],
            "large_farmers": impacts["large_farmers"]["total_income_lakhs"]
        }
        
        return {
            "impacts": income_changes,
            "gini": impacts["summary"]["gini_coefficient"],
            "full_impacts": impacts  # Keep full impacts for constraint validation
        }
    
    async def _validate_constraints(
        self,
        water_results: Dict,
        livelihood_results: Dict,
        crop_predictions: List[CropPrediction]
    ) -> Dict:
        """Validate scenario against constraints"""
        
        # Use full impacts for validation
        validation = self.constraint_validator.validate_scenario(
            water_consumption_ml=water_results["total_consumption"],
            water_budget_ml=water_results["budget"],
            livelihood_impacts=livelihood_results["full_impacts"]
        )
        
        # Convert violations to strings
        violations = [
            f"{v.constraint_name}: {v.message}"
            for v in validation.violations
        ]
        
        warnings = [
            f"{w.constraint_name}: {w.message}"
            for w in validation.warnings
        ]
        
        return {
            "violations": violations,
            "warnings": warnings,
            "is_valid": validation.is_valid
        }
    
    def _generate_template_explanation(
        self,
        total_income: float,
        water_results: Dict,
        livelihood_results: Dict
    ) -> str:
        """Generate template-based explanation (fallback)"""
        water_percentage = int(water_results['sustainability_score'] * 100)
        explanation_parts = []
        
        # Income
        explanation_parts.append(
            f"This plan could earn ₹{total_income:.2f} lakhs in total."
        )
        
        # Water
        if water_results['sustainability_score'] > 0.9:
            explanation_parts.append(
                f"Water usage is excellent - only {100 - water_percentage}% used, leaving plenty for the future."
            )
        elif water_results['sustainability_score'] > 0.7:
            explanation_parts.append(
                f"Water usage is good - using {100 - water_percentage}% of available water sustainably."
            )
        elif water_results['sustainability_score'] > 0.5:
            explanation_parts.append(
                f"Water usage is moderate at {100 - water_percentage}%. Try to save more if possible."
            )
        else:
            water_usage_ratio = water_results["total_consumption"] / water_results["budget"]
            over_limit_pct = int((water_usage_ratio - 1) * 100)
            if over_limit_pct > 0:
                explanation_parts.append(
                    f"⚠️ Water usage is {over_limit_pct}% over the limit. Consider crops that need less water."
                )
            else:
                explanation_parts.append(
                    f"⚠️ Water usage is high. Consider saving more water."
                )
        
        # Livelihoods
        impacts = livelihood_results["impacts"]
        positive_impacts = []
        negative_impacts = []
        
        for category, change in impacts.items():
            simple_name = {
                'marginal_farmers': 'small farmers',
                'landless_laborers': 'farm workers',
                'large_farmers': 'large farmers'
            }.get(category, category)
            
            if change > 5:
                positive_impacts.append(f"{simple_name} (+{change:.0f}%)")
            elif change < -5:
                negative_impacts.append(f"{simple_name} ({change:.0f}%)")
        
        if positive_impacts:
            explanation_parts.append(f"This will help: {', '.join(positive_impacts)}.")
        elif negative_impacts:
            explanation_parts.append(f"⚠️ Income may decrease for: {', '.join(negative_impacts)}.")
        else:
            explanation_parts.append("Income will stay similar for all groups.")
        
        return " ".join(explanation_parts)
    
    async def _generate_explanations(
        self,
        crop_predictions: List[CropPrediction],
        water_results: Dict,
        livelihood_results: Dict,
        village_data: Dict
    ) -> Dict:
        """Generate human-readable explanations using AI"""
        from app.services.ai_explanation_service import get_ai_explanation_service
        
        # Prepare data for AI explanation
        total_income = sum(cp.predicted_income_lakhs for cp in crop_predictions)
        crop_list = [cp.crop_name for cp in crop_predictions]
        village_name = village_data.get("name", "your village")
        
        # Get AI explanation service
        ai_service = get_ai_explanation_service()
        
        # Generate AI explanation
        try:
            explanation_text = await ai_service.generate_explanation(
                total_income=total_income,
                water_sustainability_score=water_results["sustainability_score"],
                water_consumption=water_results["total_consumption"],
                water_budget=water_results["budget"],
                livelihood_impacts=livelihood_results["impacts"],
                crop_list=crop_list,
                village_name=village_name
            )
        except Exception as e:
            logger.error(f"Error generating AI explanation: {e}")
            # Fallback to template-based explanation
            explanation_text = self._generate_template_explanation(
                total_income, water_results, livelihood_results
            )
        
        # Calculate dynamic top factors (same as before)
        total_income = sum(cp.predicted_income_lakhs for cp in crop_predictions)
        water_status = "good" if water_results["sustainability_score"] > 0.9 else "needs attention"
        water_percentage = int(water_results['sustainability_score'] * 100)
        
        explanation_parts = []
        
        # Income explanation - simple and clear
        explanation_parts.append(
            f"If you follow this plan, your village could earn ₹{total_income:.2f} lakhs in total."
        )
        
        # Water explanation - avoid technical terms
        # sustainability_score represents how sustainable the water usage is (0-1)
        # Higher score = more sustainable = using less water relative to budget
        if water_results['sustainability_score'] > 0.9:
            explanation_parts.append(
                f"Water usage looks excellent - you're only using {100 - water_percentage}% of available water, leaving plenty for the future."
            )
        elif water_results['sustainability_score'] > 0.7:
            explanation_parts.append(
                f"Water usage is good - you're using {100 - water_percentage}% of available water, which is sustainable."
            )
        elif water_results['sustainability_score'] > 0.5:
            explanation_parts.append(
                f"Water usage is moderate - you're using {100 - water_percentage}% of available water. Try to save more if possible."
            )
        else:
            # Calculate how much over the limit
            water_usage_ratio = water_results["total_consumption"] / water_results["budget"]
            over_limit_pct = int((water_usage_ratio - 1) * 100)
            if over_limit_pct > 0:
                explanation_parts.append(
                    f"⚠️ This plan uses too much water - {over_limit_pct}% over the limit. Consider growing crops that need less water."
                )
            else:
                explanation_parts.append(
                    f"⚠️ Water usage is high - you're using {100 - water_percentage}% of available water. Consider saving more water."
                )
        
        # Livelihood impact summary - who benefits
        impacts = livelihood_results["impacts"]
        positive_impacts = []
        negative_impacts = []
        
        for category, change in impacts.items():
            # Translate category names to simple terms
            simple_name = {
                'marginal_farmers': 'small farmers',
                'landless_laborers': 'farm workers',
                'large_farmers': 'large farmers'
            }.get(category, category)
            
            if change > 5:  # Significant positive impact
                positive_impacts.append(f"{simple_name} (+{change:.0f}%)")
            elif change < -5:  # Significant negative impact
                negative_impacts.append(f"{simple_name} ({change:.0f}%)")
        
        if positive_impacts:
            explanation_parts.append(
                f"This plan will help: {', '.join(positive_impacts)}."
            )
        if negative_impacts:
            explanation_parts.append(
                f"⚠️ Income may decrease for: {', '.join(negative_impacts)}."
            )
        
        if not positive_impacts and not negative_impacts:
            explanation_parts.append(
                "Income will stay about the same for all groups."
            )
        
        explanation_text = " ".join(explanation_parts)
        
        # Calculate dynamic top factors (same as before)
        total_area = sum(cp.area_hectares for cp in crop_predictions)
        crop_diversity = 0.0
        if total_area > 0:
            for cp in crop_predictions:
                proportion = cp.area_hectares / total_area
                if proportion > 0:
                    crop_diversity -= proportion * np.log(proportion)
        
        # Normalize to 0-100 scale (max diversity for 8 crops = ln(8) ≈ 2.08)
        crop_diversity_score = min(100, (crop_diversity / 2.08) * 100)
        
        # 2. Water availability - inverse of usage ratio
        water_usage_ratio = water_results["total_consumption"] / water_results["budget"]
        water_availability_score = max(0, min(100, (1 - water_usage_ratio) * 100))
        
        # 3. Labor demand - based on actual village demographics
        total_labor = sum(cp.labor_person_days for cp in crop_predictions)
        
        # Calculate realistic labor capacity from village demographics
        marginal_farmers = village_data.get("marginal_farmers_count", 50)
        landless_laborers = village_data.get("landless_laborers_count", 30)
        large_farmers = village_data.get("large_farmers_count", 20)
        
        # Realistic labor availability per category (person-days per year)
        # Marginal farmers: Work own land + some wage labor (150 days available)
        # Landless laborers: Full-time wage labor (250 days available)
        # Large farmers: Mostly manage, some labor (50 days available)
        labor_capacity = (
            marginal_farmers * 150 +
            landless_laborers * 250 +
            large_farmers * 50
        )
        
        # Calculate labor demand as percentage of capacity
        # Don't cap at 100% - show actual demand ratio
        labor_demand_ratio = (total_labor / labor_capacity) if labor_capacity > 0 else 0
        labor_demand_score = labor_demand_ratio * 100  # Can exceed 100%
        
        logger.info(f"Labor calculation: demand={total_labor:.0f} days, "
                   f"capacity={labor_capacity:.0f} days, ratio={labor_demand_ratio:.2f}")
        
        # Determine direction based on realistic thresholds
        crop_diversity_direction = "positive" if crop_diversity_score > 50 else "neutral"
        water_availability_direction = "positive" if water_availability_score > 70 else ("neutral" if water_availability_score > 40 else "negative")
        
        # Labor demand direction:
        # 40-100%: Optimal (good employment, within capacity)
        # 100-120%: High but manageable (can hire some external labor)
        # >120%: Excessive (labor shortage, negative)
        # <40%: Low (underemployment, neutral)
        if 40 <= labor_demand_score <= 100:
            labor_demand_direction = "positive"
        elif 100 < labor_demand_score <= 120:
            labor_demand_direction = "neutral"
        elif labor_demand_score > 120:
            labor_demand_direction = "negative"
        else:
            labor_demand_direction = "neutral"
        
        top_factors = [
            {"factor": "Variety of crops", "importance": round(crop_diversity_score, 1), "direction": crop_diversity_direction},
            {"factor": "Water available", "importance": round(water_availability_score, 1), "direction": water_availability_direction},
            {"factor": "Workers needed", "importance": round(labor_demand_score, 1), "direction": labor_demand_direction},
        ]
        
        # Confidence scores
        avg_confidence_yield = sum(cp.confidence_yield for cp in crop_predictions) / len(crop_predictions)
        avg_confidence_water = sum(cp.confidence_water for cp in crop_predictions) / len(crop_predictions)
        avg_confidence_income = sum(cp.confidence_income for cp in crop_predictions) / len(crop_predictions)
        
        confidence_scores = {
            "yield": avg_confidence_yield,
            "water": avg_confidence_water,
            "income": avg_confidence_income,
            "overall": (avg_confidence_yield + avg_confidence_water + avg_confidence_income) / 3
        }
        
        return {
            "text": explanation_text,
            "factors": top_factors,
            "confidence": confidence_scores,
            "crop_diversity_index": crop_diversity_score / 100,  # Return as 0-1 for database
            "labor_demand_score": labor_demand_score / 100,  # Return as 0-1 for database
            "water_availability_score": water_availability_score / 100  # Return as 0-1 for database
        }
    
    def _get_data_sources(self) -> List[Dict[str, str]]:
        """Get data source metadata"""
        if self.mode == "LOCAL":
            sources = []
            
            # Weather data source
            sources.append({
                "name": "Open-Meteo Weather API",
                "last_updated": "real-time",
                "status": "active",
                "coverage": "23 districts (AP + Karnataka)"
            })
            
            # Price data source
            sources.append({
                "name": "Indian Government Open Data (data.gov.in)",
                "last_updated": "real-time",
                "status": "active",
                "coverage": "Variety-wise daily market prices"
            })
            
            # ML models
            if self.models_loaded:
                sources.append({
                    "name": "Trained ML Models (XGBoost)",
                    "last_updated": "2024-01-15",
                    "status": "active",
                    "models": "yield, water, income predictors"
                })
            else:
                sources.append({
                    "name": "Mock Predictions",
                    "last_updated": "2024-01-15",
                    "status": "synthetic"
                })
            
            return sources
        else:
            return [
                {"name": "Open-Meteo Weather API", "last_updated": "real-time", "status": "active"},
                {"name": "Indian Government Open Data", "last_updated": "real-time", "status": "active"},
                {"name": "AWS SageMaker ML Models", "last_updated": "2024-01-15", "status": "active"},
                {"name": "Groundwater Monitoring", "last_updated": "2024-01-10", "status": "active"}
            ]
    
    def _get_model_versions(self) -> Dict[str, str]:
        """Get ML model version metadata"""
        if self.mode == "LOCAL":
            if self.models_loaded:
                return {
                    "yield_model": "xgboost-v1.0 (R²=0.72)",
                    "water_model": "xgboost-v1.0 (R²=0.89)",
                    "income_model": "xgboost-v1.0 (R²=0.99)",
                    "explainability": "feature-importance-v1.0"
                }
            else:
                return {
                    "yield_model": "mock-v1.0",
                    "water_model": "mock-v1.0",
                    "income_model": "mock-v1.0",
                    "explainability": "mock-v1.0"
                }
        else:
            return {
                "yield_model": "sagemaker-xgboost-v2.3",
                "water_model": "sagemaker-pinn-v1.8",
                "income_model": "sagemaker-ensemble-v2.1",
                "explainability": "shap-v1.0"
            }


def get_simulation_service(mode: str = "LOCAL") -> ScenarioSimulationService:
    """
    Factory function to create simulation service
    
    Args:
        mode: "LOCAL" for mock predictions, "AWS" for real SageMaker
    
    Returns:
        ScenarioSimulationService instance
    """
    return ScenarioSimulationService(mode=mode)
