"""Village endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.core.logging import get_logger
from app.core.database import get_db
from app.models.village import Village

logger = get_logger(__name__)
router = APIRouter()


@router.get("/")
async def list_villages(db: AsyncSession = Depends(get_db)):
    """List all villages.
    
    Returns:
        List of villages
    """
    logger.info("Listing villages")
    result = await db.execute(select(Village))
    villages = result.scalars().all()
    
    return [
        {
            "id": v.id,
            "name": v.name,
            "state": v.state,
            "district": v.district,
            "total_area_hectares": v.total_area_hectares,
            "cultivated_area_hectares": v.cultivated_area_hectares,
            "total_households": v.total_households
        }
        for v in villages
    ]


@router.get("/{village_id}")
async def get_village(village_id: str, db: AsyncSession = Depends(get_db)):
    """Get village details.
    
    Args:
        village_id: Village identifier
        
    Returns:
        Village details
    """
    logger.info(f"Getting village details: {village_id}")
    result = await db.execute(select(Village).where(Village.id == village_id))
    village = result.scalar_one_or_none()
    
    if not village:
        raise HTTPException(status_code=404, detail=f"Village {village_id} not found")
    
    return {
        "id": village.id,
        "name": village.name,
        "state": village.state,
        "district": village.district,
        "block": village.block,
        "latitude": village.latitude,
        "longitude": village.longitude,
        "total_area_hectares": village.total_area_hectares,
        "cultivated_area_hectares": village.cultivated_area_hectares,
        "soil_properties": village.soil_properties,
        "total_households": village.total_households,
        "marginal_farmers_count": village.marginal_farmers_count,
        "landless_laborers_count": village.landless_laborers_count,
        "large_farmers_count": village.large_farmers_count,
        "current_groundwater_depth_m": village.current_groundwater_depth_m,
        "language_preference": village.language_preference,
        "preferred_units": village.preferred_units
    }


@router.get("/{village_id}/water-budget")
async def get_water_budget(
    village_id: str,
    season: str = "kharif",
    year: int = 2024,
    db: AsyncSession = Depends(get_db)
):
    """Get village water budget.
    
    Args:
        village_id: Village identifier
        season: Season (kharif or rabi), defaults to kharif
        year: Year for calculation, defaults to current year
        
    Returns:
        Water budget information including available budget and usage percentage
    """
    from app.services.water_budget_service import WaterBudgetCalculator
    from datetime import datetime
    
    logger.info(f"Getting water budget for village {village_id}, {season} {year}")
    
    # Verify village exists
    result = await db.execute(select(Village).where(Village.id == village_id))
    village = result.scalar_one_or_none()
    
    if not village:
        raise HTTPException(status_code=404, detail=f"Village {village_id} not found")
    
    try:
        # Calculate water budget
        calculator = WaterBudgetCalculator(db)
        budget_data = await calculator.calculate_water_budget(
            village_id=village_id,
            season=season,
            year=year
        )
        
        # Calculate usage percentage (if there are scenarios)
        # For now, return available budget percentage
        available_pct = 100.0  # Default to 100% available
        
        return {
            "village_id": village_id,
            "village_name": village.name,
            "season": season,
            "year": year,
            "water_budget_ml": budget_data.get("water_budget_ml", 0),
            "available_percentage": available_pct,
            "rainfall_contribution_ml": budget_data.get("rainfall_contribution_ml", 0),
            "groundwater_storage_ml": budget_data.get("groundwater_storage_ml", 0),
            "current_groundwater_depth_m": budget_data.get("current_groundwater_depth_m"),
            "is_critical": budget_data.get("is_critical", False),
            "warnings": budget_data.get("warnings", []),
            "data_freshness": budget_data.get("data_freshness", {}),
            "calculation_timestamp": budget_data.get("calculation_timestamp", datetime.utcnow().isoformat())
        }
    except Exception as e:
        logger.error(f"Failed to calculate water budget: {e}")
        # Return a default response if calculation fails
        return {
            "village_id": village_id,
            "village_name": village.name,
            "season": season,
            "year": year,
            "water_budget_ml": 0,
            "available_percentage": 85.0,  # Default fallback
            "warnings": [f"Water budget calculation unavailable: {str(e)}"],
            "is_critical": False
        }
