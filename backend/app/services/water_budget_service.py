"""
Water Budget Service

Calculates available water budget for villages using the formula:
Water_Budget = (rainfall × area × runoff_coefficient) + groundwater_storage - reserve_threshold

This is a deterministic calculation service (not ML-based) that:
- Fetches latest rainfall data from TimescaleDB
- Fetches latest groundwater measurements
- Calculates water budget per village
- Caches results for performance
- Updates when new data arrives

Requirements: 2.1, 2.2
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, date
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.village import Village
from app.models.weather_data import WeatherData
from app.models.groundwater_data import GroundwaterData
from app.core.errors import DataNotFoundError, CalculationError

logger = logging.getLogger(__name__)


# Constants
RUNOFF_COEFFICIENT = 0.3  # 30% of rainfall contributes to groundwater recharge
DEFAULT_RESERVE_THRESHOLD_ML = 10.0  # Million liters - minimum reserve to maintain
CRITICAL_GROUNDWATER_DEPTH_M = 20.0  # Meters - critical depth threshold
DATA_FRESHNESS_WARNING_DAYS = 7  # Days - warn if data is older than this
DATA_FRESHNESS_CRITICAL_DAYS = 30  # Days - critical if data is older than this


class WaterBudgetCalculator:
    """Service for calculating village water budgets"""
    
    def __init__(self, db: AsyncSession):
        """
        Initialize water budget calculator
        
        Args:
            db: Database session
        """
        self.db = db
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._cache_ttl_seconds = 3600  # 1 hour cache TTL
    
    async def calculate_water_budget(
        self,
        village_id: str,
        season: str,
        year: int,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Calculate available water budget for a village
        
        Formula: (rainfall × area × runoff_coefficient) + groundwater_storage - reserve_threshold
        
        Args:
            village_id: Village identifier
            season: Season (kharif or rabi)
            year: Year for calculation
            use_cache: Whether to use cached results
        
        Returns:
            Dictionary with water budget calculation results:
            {
                'water_budget_ml': float,  # Million liters
                'rainfall_contribution_ml': float,
                'groundwater_storage_ml': float,
                'reserve_threshold_ml': float,
                'current_groundwater_depth_m': float,
                'is_critical': bool,
                'data_freshness': dict,
                'calculation_timestamp': str,
                'warnings': list
            }
        
        Raises:
            DataNotFoundError: If village or required data not found
            CalculationError: If calculation fails
        """
        try:
            # Check cache
            cache_key = f"{village_id}_{season}_{year}"
            if use_cache and cache_key in self._cache:
                cached = self._cache[cache_key]
                cache_age = (datetime.utcnow() - cached['cached_at']).total_seconds()
                if cache_age < self._cache_ttl_seconds:
                    logger.info(f"Using cached water budget for {village_id} (age: {cache_age:.0f}s)")
                    return cached['data']
            
            logger.info(f"Calculating water budget for village {village_id}, {season} {year}")
            
            # Fetch village data
            village = await self._get_village(village_id)
            
            # Determine date range for season
            start_date, end_date = self._get_season_dates(season, year)
            
            # Fetch rainfall data
            rainfall_data = await self._get_rainfall_data(village_id, start_date, end_date)
            
            # Fetch groundwater data
            groundwater_data = await self._get_groundwater_data(village_id, end_date)
            
            # Calculate components
            rainfall_contribution_ml = self._calculate_rainfall_contribution(
                rainfall_mm=rainfall_data['total_rainfall_mm'],
                area_hectares=village.cultivated_area_hectares
            )
            
            groundwater_storage_ml = self._calculate_groundwater_storage(
                depth_m=groundwater_data['depth_m'],
                area_hectares=village.cultivated_area_hectares
            )
            
            reserve_threshold_ml = self._get_reserve_threshold(village)
            
            # Calculate total water budget
            water_budget_ml = (
                rainfall_contribution_ml +
                groundwater_storage_ml -
                reserve_threshold_ml
            )
            
            # Check if groundwater is critical
            is_critical = groundwater_data['depth_m'] > CRITICAL_GROUNDWATER_DEPTH_M
            
            # Assess data freshness
            data_freshness = self._assess_data_freshness(
                rainfall_data['last_update'],
                groundwater_data['last_update']
            )
            
            # Generate warnings
            warnings = self._generate_warnings(
                is_critical=is_critical,
                groundwater_depth=groundwater_data['depth_m'],
                data_freshness=data_freshness,
                water_budget=water_budget_ml
            )
            
            result = {
                'water_budget_ml': round(water_budget_ml, 2),
                'rainfall_contribution_ml': round(rainfall_contribution_ml, 2),
                'groundwater_storage_ml': round(groundwater_storage_ml, 2),
                'reserve_threshold_ml': round(reserve_threshold_ml, 2),
                'current_groundwater_depth_m': round(groundwater_data['depth_m'], 2),
                'is_critical': is_critical,
                'data_freshness': data_freshness,
                'calculation_timestamp': datetime.utcnow().isoformat(),
                'warnings': warnings,
                'season': season,
                'year': year,
                'village_id': village_id
            }
            
            # Cache result
            self._cache[cache_key] = {
                'data': result,
                'cached_at': datetime.utcnow()
            }
            
            logger.info(
                f"Water budget calculated: {water_budget_ml:.2f} ML "
                f"(rainfall: {rainfall_contribution_ml:.2f}, "
                f"groundwater: {groundwater_storage_ml:.2f}, "
                f"reserve: {reserve_threshold_ml:.2f})"
            )
            
            return result
            
        except DataNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Water budget calculation failed: {str(e)}")
            raise CalculationError(f"Failed to calculate water budget: {str(e)}")
    
    async def check_scenario_water_compliance(
        self,
        village_id: str,
        season: str,
        year: int,
        total_water_consumption_ml: float
    ) -> Dict[str, Any]:
        """
        Check if a scenario's water consumption complies with water budget
        
        Args:
            village_id: Village identifier
            season: Season
            year: Year
            total_water_consumption_ml: Total water consumption in million liters
        
        Returns:
            Dictionary with compliance check results:
            {
                'is_compliant': bool,
                'water_budget_ml': float,
                'consumption_ml': float,
                'usage_percentage': float,
                'exceeds_by_ml': float,
                'exceeds_by_percentage': float,
                'warning_message': str,
                'is_sustainable': bool
            }
        """
        try:
            # Get water budget
            budget_data = await self.calculate_water_budget(village_id, season, year)
            water_budget_ml = budget_data['water_budget_ml']
            
            # Calculate usage
            usage_percentage = (total_water_consumption_ml / water_budget_ml * 100) if water_budget_ml > 0 else 0
            
            # Check compliance (allow 10% buffer)
            is_compliant = total_water_consumption_ml <= (water_budget_ml * 1.1)
            
            # Check sustainability (< 80% is sustainable)
            is_sustainable = total_water_consumption_ml < (water_budget_ml * 0.8)
            
            # Calculate excess
            exceeds_by_ml = max(0, total_water_consumption_ml - water_budget_ml)
            exceeds_by_percentage = (exceeds_by_ml / water_budget_ml * 100) if water_budget_ml > 0 else 0
            
            # Generate warning message
            warning_message = None
            if not is_compliant:
                warning_message = (
                    f"This scenario requires {exceeds_by_percentage:.0f}% more water than available"
                )
            
            result = {
                'is_compliant': is_compliant,
                'water_budget_ml': round(water_budget_ml, 2),
                'consumption_ml': round(total_water_consumption_ml, 2),
                'usage_percentage': round(usage_percentage, 1),
                'exceeds_by_ml': round(exceeds_by_ml, 2),
                'exceeds_by_percentage': round(exceeds_by_percentage, 1),
                'warning_message': warning_message,
                'is_sustainable': is_sustainable
            }
            
            logger.info(
                f"Water compliance check: {usage_percentage:.1f}% of budget "
                f"(compliant: {is_compliant}, sustainable: {is_sustainable})"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Water compliance check failed: {str(e)}")
            raise CalculationError(f"Failed to check water compliance: {str(e)}")
    
    async def invalidate_cache(self, village_id: str) -> None:
        """
        Invalidate cached water budget for a village
        
        Args:
            village_id: Village identifier
        """
        keys_to_remove = [key for key in self._cache.keys() if key.startswith(village_id)]
        for key in keys_to_remove:
            del self._cache[key]
        logger.info(f"Invalidated {len(keys_to_remove)} cache entries for village {village_id}")
    
    # Private helper methods
    
    async def _get_village(self, village_id: str) -> Village:
        """Fetch village data"""
        result = await self.db.execute(
            select(Village).where(Village.id == village_id)
        )
        village = result.scalar_one_or_none()
        
        if not village:
            raise DataNotFoundError(f"Village {village_id} not found")
        
        return village
    
    def _get_season_dates(self, season: str, year: int) -> tuple[date, date]:
        """
        Get start and end dates for a season
        
        Args:
            season: Season (kharif or rabi)
            year: Year
        
        Returns:
            Tuple of (start_date, end_date)
        """
        if season.lower() == "kharif":
            # Kharif: June-October
            start_date = date(year, 6, 1)
            end_date = date(year, 10, 31)
        elif season.lower() == "rabi":
            # Rabi: November-March (next year)
            start_date = date(year, 11, 1)
            end_date = date(year + 1, 3, 31)
        else:
            raise ValueError(f"Invalid season: {season}. Must be 'kharif' or 'rabi'")
        
        return start_date, end_date
    
    async def _get_rainfall_data(
        self,
        village_id: str,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """
        Fetch rainfall data from Open-Meteo API
        
        Returns:
            Dictionary with total_rainfall_mm and last_update
        """
        from app.services.weather_service import WeatherService
        
        # Get village to find district
        village = await self._get_village(village_id)
        
        # Initialize weather service
        weather_service = WeatherService()
        
        try:
            # Fetch historical weather data from Open-Meteo API
            weather_data = await weather_service.get_historical_weather(
                district=village.district,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat()
            )
            
            # Calculate total rainfall
            total_rainfall = sum(w.rainfall for w in weather_data)
            last_update = end_date if weather_data else None
            
            logger.info(f"Fetched rainfall data from Open-Meteo API for {village.district}: {total_rainfall:.2f} mm")
            
            return {
                'total_rainfall_mm': total_rainfall,
                'last_update': last_update
            }
        
        except Exception as e:
            logger.error(f"Error fetching rainfall from Open-Meteo API: {e}")
            # Fallback to database if API fails
            result = await self.db.execute(
                select(
                    func.sum(WeatherData.rainfall_mm).label('total_rainfall'),
                    func.max(WeatherData.date).label('last_date')
                )
                .where(
                    WeatherData.village_id == village_id,
                    WeatherData.date >= start_date,
                    WeatherData.date <= end_date,
                    WeatherData.rainfall_mm.isnot(None)
                )
            )
            row = result.first()
            
            if not row or row.total_rainfall is None:
                logger.warning(f"No rainfall data found for {village_id} between {start_date} and {end_date}")
                total_rainfall = 0.0
                last_update = None
            else:
                total_rainfall = float(row.total_rainfall)
                last_update = row.last_date
            
            return {
                'total_rainfall_mm': total_rainfall,
                'last_update': last_update
            }
        
        finally:
            await weather_service.close()
    
    async def _get_groundwater_data(
        self,
        village_id: str,
        reference_date: date
    ) -> Dict[str, Any]:
        """
        Fetch latest groundwater measurement from CSV files
        
        Returns:
            Dictionary with depth_m and last_update
        """
        from app.services.groundwater_csv_service import get_groundwater_service
        
        # Get village to find district
        village = await self._get_village(village_id)
        
        # Get groundwater service
        gw_service = get_groundwater_service()
        
        # Get groundwater depth from CSV
        depth = gw_service.get_groundwater_depth(village.district)
        
        if depth is None:
            # Fallback to database if CSV data not available
            result = await self.db.execute(
                select(GroundwaterData)
                .where(
                    GroundwaterData.village_id == village_id,
                    GroundwaterData.date <= reference_date
                )
                .order_by(desc(GroundwaterData.date))
                .limit(1)
            )
            groundwater = result.scalar_one_or_none()
            
            if not groundwater:
                raise DataNotFoundError(
                    f"No groundwater data found for village {village_id} (district: {village.district})"
                )
            
            return {
                'depth_m': groundwater.depth_meters,
                'last_update': groundwater.date
            }
        
        # Use CSV data (latest timestamp is 31-12-2025)
        return {
            'depth_m': depth,
            'last_update': date(2025, 12, 31)
        }
    
    def _calculate_rainfall_contribution(
        self,
        rainfall_mm: float,
        area_hectares: float
    ) -> float:
        """
        Calculate rainfall contribution to water budget
        
        Formula: rainfall_mm × area_hectares × runoff_coefficient
        
        Args:
            rainfall_mm: Total rainfall in millimeters
            area_hectares: Cultivated area in hectares
        
        Returns:
            Rainfall contribution in million liters
        """
        # Convert: mm × hectares × 10 = cubic meters
        # Then: cubic meters / 1000 = million liters
        cubic_meters = rainfall_mm * area_hectares * 10
        million_liters = cubic_meters / 1000
        
        # Apply runoff coefficient
        contribution = million_liters * RUNOFF_COEFFICIENT
        
        return contribution
    
    def _calculate_groundwater_storage(
        self,
        depth_m: float,
        area_hectares: float
    ) -> float:
        """
        Calculate available groundwater storage
        
        This is a simplified calculation. In reality, storage depends on:
        - Aquifer properties (porosity, specific yield)
        - Saturated thickness
        - Recharge rate
        
        For MVP, we use a simplified formula based on depth and area.
        
        Args:
            depth_m: Groundwater depth in meters
            area_hectares: Cultivated area in hectares
        
        Returns:
            Groundwater storage in million liters
        """
        # Simplified calculation: assume specific yield of 0.15 (15%)
        # and available storage from 0 to current depth
        specific_yield = 0.15
        
        # Calculate volume: area × depth × specific_yield
        # area in m² = hectares × 10,000
        # volume in m³ = area_m² × depth_m × specific_yield
        area_m2 = area_hectares * 10000
        volume_m3 = area_m2 * depth_m * specific_yield
        
        # Convert to million liters
        million_liters = volume_m3 / 1000
        
        return million_liters
    
    def _get_reserve_threshold(self, village: Village) -> float:
        """
        Get reserve threshold for village
        
        For MVP, use default value. In future, this could be:
        - Configured per village
        - Based on household water needs
        - Based on ecological requirements
        
        Args:
            village: Village object
        
        Returns:
            Reserve threshold in million liters
        """
        # For MVP, use default
        return DEFAULT_RESERVE_THRESHOLD_ML
    
    def _assess_data_freshness(
        self,
        rainfall_last_update: Optional[date],
        groundwater_last_update: Optional[date]
    ) -> Dict[str, Any]:
        """
        Assess freshness of data sources
        
        Returns:
            Dictionary with freshness assessment for each source
        """
        today = date.today()
        
        def assess_date(last_update: Optional[date]) -> Dict[str, Any]:
            if last_update is None:
                return {
                    'status': 'missing',
                    'days_old': None,
                    'last_update': None
                }
            
            days_old = (today - last_update).days
            
            if days_old <= DATA_FRESHNESS_WARNING_DAYS:
                status = 'fresh'
            elif days_old <= DATA_FRESHNESS_CRITICAL_DAYS:
                status = 'stale'
            else:
                status = 'critical'
            
            return {
                'status': status,
                'days_old': days_old,
                'last_update': last_update.isoformat()
            }
        
        return {
            'rainfall': assess_date(rainfall_last_update),
            'groundwater': assess_date(groundwater_last_update)
        }
    
    def _generate_warnings(
        self,
        is_critical: bool,
        groundwater_depth: float,
        data_freshness: Dict[str, Any],
        water_budget: float
    ) -> list[str]:
        """Generate warning messages based on conditions"""
        warnings = []
        
        # Critical groundwater warning
        if is_critical:
            warnings.append(
                f"Critical Groundwater Alert: Current depth {groundwater_depth:.1f} meters"
            )
        
        # Data freshness warnings
        for source, freshness in data_freshness.items():
            if freshness['status'] == 'stale':
                warnings.append(
                    f"{source.capitalize()} data is {freshness['days_old']} days old. "
                    f"Predictions may be less accurate."
                )
            elif freshness['status'] == 'critical':
                warnings.append(
                    f"{source.capitalize()} data is {freshness['days_old']} days old. "
                    f"Data is critically outdated."
                )
            elif freshness['status'] == 'missing':
                warnings.append(
                    f"{source.capitalize()} data is missing. "
                    f"Using conservative estimates."
                )
        
        # Low water budget warning
        if water_budget < 50:  # Less than 50 million liters
            warnings.append(
                f"Low water budget: Only {water_budget:.1f} million liters available"
            )
        
        return warnings


# Factory function for dependency injection
def get_water_budget_calculator(db: AsyncSession) -> WaterBudgetCalculator:
    """
    Factory function to create WaterBudgetCalculator instance
    
    Args:
        db: Database session
    
    Returns:
        WaterBudgetCalculator instance
    """
    return WaterBudgetCalculator(db)
