"""Dashboard endpoints."""

from fastapi import APIRouter, Depends
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/{village_id}")
async def get_village_dashboard(village_id: str):
    """Get village dashboard data.
    
    Args:
        village_id: Village identifier
        
    Returns:
        Dashboard data
    """
    logger.info("Getting village dashboard", village_id=village_id)
    # TODO: Implement dashboard data aggregation
    return {"village_id": village_id, "message": "Dashboard endpoint - to be implemented"}
