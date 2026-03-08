"""
Livelihood Impact Service

Agent-based simulation model that calculates income impacts across different household categories.
This service models the village economy by simulating:
- Labor demand from different crops
- Wage rate equilibrium based on supply/demand
- Income distribution across household categories

Requirements: 5.1, 5.2
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


# Household category definitions
@dataclass
class HouseholdCategory:
    """Represents a household category in the village"""
    name: str
    land_hectares: float  # Average land owned
    labor_capacity_days: float  # Person-days available per year
    population_share: float  # Percentage of village population


# Standard household categories
HOUSEHOLD_CATEGORIES = {
    'marginal_farmers': HouseholdCategory(
        name='Marginal Farmers',
        land_hectares=1.0,  # < 2 hectares
        labor_capacity_days=300,  # Can work 300 days/year
        population_share=0.50  # 50% of village
    ),
    'landless_laborers': HouseholdCategory(
        name='Landless Laborers',
        land_hectares=0.0,  # No land
        labor_capacity_days=300,
        population_share=0.30  # 30% of village
    ),
    'large_farmers': HouseholdCategory(
        name='Large Farmers',
        land_hectares=7.0,  # > 5 hectares
        labor_capacity_days=200,  # Less available for labor (manage farm)
        population_share=0.20  # 20% of village
    )
}


# Crop labor requirements (person-days per hectare)
CROP_LABOR_REQUIREMENTS = {
    'rice': 120,
    'wheat': 60,
    'sugarcane': 200,
    'cotton': 80,
    'maize': 50,
    'soybean': 40,
    'mechanized': 20  # Highly mechanized crops
}


# Base wage rate (INR per person-day)
BASE_WAGE_RATE = 300  # INR per day


class LivelihoodImpactModel:
    """
    Agent-based simulation model for calculating livelihood impacts
    
    The model simulates:
    1. Labor demand from crop allocations
    2. Labor supply from household categories
    3. Wage rate equilibrium
    4. Income distribution across categories
    """
    
    def __init__(self, village_area_hectares: float, village_population: int = 1000):
        """
        Initialize livelihood impact model
        
        Args:
            village_area_hectares: Total cultivated area in village
            village_population: Total village population (for scaling)
        """
        self.village_area = village_area_hectares
        self.village_population = village_population
        
        # Calculate number of households per category
        self.households_per_category = {
            category_id: int(village_population * category.population_share / 5)  # Assume 5 people per household
            for category_id, category in HOUSEHOLD_CATEGORIES.items()
        }
        
        logger.info(
            f"Initialized livelihood model for village: "
            f"{village_area_hectares} ha, {village_population} people, "
            f"{sum(self.households_per_category.values())} households"
        )
    
    def calculate_labor_demand(self, crop_allocations: List[Dict[str, Any]]) -> float:
        """
        Calculate total labor demand from crop allocations
        
        Args:
            crop_allocations: List of {crop_type: str, area_hectares: float}
        
        Returns:
            Total labor demand in person-days
        """
        total_labor_demand = 0.0
        
        for allocation in crop_allocations:
            crop_type = allocation['crop_type'].lower()
            area = allocation['area_hectares']
            
            # Get labor requirement for this crop
            labor_per_ha = CROP_LABOR_REQUIREMENTS.get(crop_type, 60)  # Default 60 days/ha
            
            labor_demand = area * labor_per_ha
            total_labor_demand += labor_demand
            
            logger.debug(
                f"Crop {crop_type}: {area:.2f} ha × {labor_per_ha} days/ha = {labor_demand:.0f} person-days"
            )
        
        logger.info(f"Total labor demand: {total_labor_demand:.0f} person-days")
        return total_labor_demand
    
    def calculate_labor_supply(self) -> float:
        """
        Calculate total labor supply from all household categories
        
        Returns:
            Total labor supply in person-days
        """
        total_labor_supply = 0.0
        
        for category_id, category in HOUSEHOLD_CATEGORIES.items():
            num_households = self.households_per_category[category_id]
            
            # Labor supply = households × labor capacity per household
            labor_supply = num_households * category.labor_capacity_days
            total_labor_supply += labor_supply
            
            logger.debug(
                f"{category.name}: {num_households} households × {category.labor_capacity_days} days = "
                f"{labor_supply:.0f} person-days"
            )
        
        logger.info(f"Total labor supply: {total_labor_supply:.0f} person-days")
        return total_labor_supply
    
    def calculate_wage_rate(self, labor_demand: float, labor_supply: float) -> float:
        """
        Calculate equilibrium wage rate based on supply and demand
        
        Uses simple supply-demand model:
        - If demand > supply: wage increases (labor shortage)
        - If demand < supply: wage decreases (labor surplus)
        - Wage rate bounded between 0.7× and 1.5× base rate
        
        Args:
            labor_demand: Total labor demand in person-days
            labor_supply: Total labor supply in person-days
        
        Returns:
            Equilibrium wage rate in INR per person-day
        """
        if labor_supply == 0:
            return BASE_WAGE_RATE * 1.5  # Maximum wage if no supply
        
        # Calculate demand/supply ratio
        demand_supply_ratio = labor_demand / labor_supply
        
        # Wage adjustment factor (logarithmic to avoid extreme values)
        # ratio = 0.5 → factor = 0.85 (surplus labor, lower wages)
        # ratio = 1.0 → factor = 1.0 (equilibrium)
        # ratio = 2.0 → factor = 1.15 (shortage, higher wages)
        import math
        wage_factor = 1.0 + 0.3 * math.log(demand_supply_ratio)
        
        # Bound wage factor between 0.7 and 1.5
        wage_factor = max(0.7, min(1.5, wage_factor))
        
        wage_rate = BASE_WAGE_RATE * wage_factor
        
        logger.info(
            f"Wage calculation: demand/supply = {demand_supply_ratio:.2f}, "
            f"factor = {wage_factor:.2f}, wage = ₹{wage_rate:.0f}/day"
        )
        
        return wage_rate
    
    def calculate_farm_income(
        self,
        category_id: str,
        crop_allocations: List[Dict[str, Any]],
        predicted_yields: Dict[str, float],
        predicted_incomes: Dict[str, float]
    ) -> float:
        """
        Calculate farm income for a household category
        
        Args:
            category_id: Household category identifier
            crop_allocations: List of crop allocations
            predicted_yields: Predicted yields by crop type (tons/ha)
            predicted_incomes: Predicted gross income by crop type (lakhs INR/ha)
        
        Returns:
            Average farm income per household in lakhs INR
        """
        category = HOUSEHOLD_CATEGORIES[category_id]
        
        if category.land_hectares == 0:
            return 0.0  # Landless laborers have no farm income
        
        # Calculate income per hectare (weighted average across crops)
        total_area = sum(alloc['area_hectares'] for alloc in crop_allocations)
        
        if total_area == 0:
            return 0.0
        
        weighted_income_per_ha = 0.0
        for allocation in crop_allocations:
            crop_type = allocation['crop_type']
            area = allocation['area_hectares']
            
            # Get predicted income for this crop
            income_per_ha = predicted_incomes.get(crop_type, 0.5)  # Default 0.5 lakhs/ha
            
            # Weight by area proportion
            weight = area / total_area
            weighted_income_per_ha += income_per_ha * weight
        
        # Farm income = land owned × income per hectare
        farm_income = category.land_hectares * weighted_income_per_ha
        
        logger.debug(
            f"{category.name} farm income: {category.land_hectares} ha × "
            f"₹{weighted_income_per_ha:.2f} lakhs/ha = ₹{farm_income:.2f} lakhs"
        )
        
        return farm_income
    
    def calculate_wage_income(
        self,
        category_id: str,
        labor_demand: float,
        labor_supply: float,
        wage_rate: float
    ) -> float:
        """
        Calculate wage labor income for a household category
        
        Args:
            category_id: Household category identifier
            labor_demand: Total labor demand in person-days
            labor_supply: Total labor supply in person-days
            wage_rate: Equilibrium wage rate in INR per person-day
        
        Returns:
            Average wage income per household in lakhs INR
        """
        category = HOUSEHOLD_CATEGORIES[category_id]
        num_households = self.households_per_category[category_id]
        
        if num_households == 0:
            return 0.0
        
        # Calculate labor days worked by this category
        # If demand < supply: not all labor is employed
        employment_rate = min(1.0, labor_demand / labor_supply) if labor_supply > 0 else 0.0
        
        # Days worked = labor capacity × employment rate
        days_worked_per_household = category.labor_capacity_days * employment_rate
        
        # Wage income = days worked × wage rate
        wage_income_inr = days_worked_per_household * wage_rate
        
        # Convert to lakhs INR
        wage_income_lakhs = wage_income_inr / 100000
        
        logger.debug(
            f"{category.name} wage income: {days_worked_per_household:.0f} days × "
            f"₹{wage_rate:.0f}/day = ₹{wage_income_lakhs:.2f} lakhs"
        )
        
        return wage_income_lakhs
    
    def calculate_impacts(
        self,
        crop_allocations: List[Dict[str, Any]],
        predicted_yields: Dict[str, float],
        predicted_incomes: Dict[str, float],
        baseline_incomes: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Calculate livelihood impacts for all household categories
        
        Args:
            crop_allocations: List of {crop_type: str, area_hectares: float}
            predicted_yields: Predicted yields by crop type (tons/ha)
            predicted_incomes: Predicted gross income by crop type (lakhs INR/ha)
            baseline_incomes: Optional baseline incomes by category for comparison
        
        Returns:
            Dictionary with impacts by category:
            {
                'marginal_farmers': {
                    'farm_income_lakhs': float,
                    'wage_income_lakhs': float,
                    'total_income_lakhs': float,
                    'income_change_pct': float,
                    'per_ha_income_lakhs': float
                },
                ...
                'summary': {
                    'total_labor_demand': float,
                    'total_labor_supply': float,
                    'wage_rate_inr': float,
                    'employment_rate': float,
                    'gini_coefficient': float
                }
            }
        """
        logger.info("Calculating livelihood impacts...")
        
        # Calculate labor market equilibrium
        labor_demand = self.calculate_labor_demand(crop_allocations)
        labor_supply = self.calculate_labor_supply()
        wage_rate = self.calculate_wage_rate(labor_demand, labor_supply)
        employment_rate = min(1.0, labor_demand / labor_supply) if labor_supply > 0 else 0.0
        
        # Calculate impacts for each category
        impacts = {}
        all_incomes = []
        
        for category_id, category in HOUSEHOLD_CATEGORIES.items():
            # Calculate farm income
            farm_income = self.calculate_farm_income(
                category_id, crop_allocations, predicted_yields, predicted_incomes
            )
            
            # Calculate wage income
            wage_income = self.calculate_wage_income(
                category_id, labor_demand, labor_supply, wage_rate
            )
            
            # Total income
            total_income = farm_income + wage_income
            
            # Per-hectare income (for fairness comparison)
            per_ha_income = total_income / category.land_hectares if category.land_hectares > 0 else 0.0
            
            # Calculate income change percentage
            income_change_pct = 0.0
            if baseline_incomes and category_id in baseline_incomes:
                baseline = baseline_incomes[category_id]
                if baseline > 0:
                    income_change_pct = ((total_income - baseline) / baseline) * 100
            
            impacts[category_id] = {
                'category_name': category.name,
                'farm_income_lakhs': round(farm_income, 2),
                'wage_income_lakhs': round(wage_income, 2),
                'total_income_lakhs': round(total_income, 2),
                'income_change_pct': round(income_change_pct, 1),
                'per_ha_income_lakhs': round(per_ha_income, 2),
                'land_hectares': category.land_hectares,
                'population_share': category.population_share
            }
            
            # Collect incomes for Gini calculation
            num_households = self.households_per_category[category_id]
            all_incomes.extend([total_income] * num_households)
            
            logger.info(
                f"{category.name}: Farm ₹{farm_income:.2f}L + Wage ₹{wage_income:.2f}L = "
                f"Total ₹{total_income:.2f}L ({income_change_pct:+.1f}%)"
            )
        
        # Calculate Gini coefficient
        gini = self._calculate_gini_coefficient(all_incomes)
        
        # Summary statistics
        impacts['summary'] = {
            'total_labor_demand': round(labor_demand, 0),
            'total_labor_supply': round(labor_supply, 0),
            'wage_rate_inr': round(wage_rate, 0),
            'employment_rate': round(employment_rate, 2),
            'gini_coefficient': round(gini, 3)
        }
        
        logger.info(
            f"Summary: Labor demand {labor_demand:.0f}, supply {labor_supply:.0f}, "
            f"wage ₹{wage_rate:.0f}/day, employment {employment_rate:.1%}, Gini {gini:.3f}"
        )
        
        return impacts
    
    def _calculate_gini_coefficient(self, incomes: List[float]) -> float:
        """
        Calculate Gini coefficient for income distribution
        
        Gini coefficient ranges from 0 (perfect equality) to 1 (perfect inequality)
        
        Args:
            incomes: List of incomes
        
        Returns:
            Gini coefficient
        """
        if not incomes or len(incomes) == 0:
            return 0.0
        
        # Sort incomes
        sorted_incomes = sorted(incomes)
        n = len(sorted_incomes)
        
        # Calculate Gini using formula: G = (2 * sum(i * x_i)) / (n * sum(x_i)) - (n + 1) / n
        cumsum = 0.0
        for i, income in enumerate(sorted_incomes, 1):
            cumsum += i * income
        
        total_income = sum(sorted_incomes)
        
        if total_income == 0:
            return 0.0
        
        gini = (2 * cumsum) / (n * total_income) - (n + 1) / n
        
        return max(0.0, min(1.0, gini))  # Bound between 0 and 1


# Factory function for dependency injection
def get_livelihood_impact_model(village_area_hectares: float, village_population: int = 1000) -> LivelihoodImpactModel:
    """
    Factory function to create LivelihoodImpactModel instance
    
    Args:
        village_area_hectares: Total cultivated area in village
        village_population: Total village population
    
    Returns:
        LivelihoodImpactModel instance
    """
    return LivelihoodImpactModel(village_area_hectares, village_population)
