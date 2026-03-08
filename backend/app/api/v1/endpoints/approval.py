"""Approval workflow endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from typing import List
from datetime import datetime

from app.core.logging import get_logger
from app.core.database import get_db
from app.models.scenario import Scenario, ScenarioStatus
from app.models.approval import Approval
from app.models.user import User, UserRole
from app.api.v1.schemas.approval import (
    ApprovalAction,
    ApprovalResponse,
    PendingScenarioSummary,
    ApprovalQueueResponse,
)

logger = get_logger(__name__)
router = APIRouter()


# Mock current user for testing (in production, this would come from JWT token)
async def get_current_user(db: AsyncSession = Depends(get_db)) -> User:
    """Get current authenticated user (mock for now)."""
    # TODO: Replace with real JWT authentication
    # For now, create/return a mock user with approval permissions
    from app.models.village import Village
    
    # Try to find existing mock approver
    result = await db.execute(
        select(User).where(User.id == "mock_approver")
    )
    user = result.scalar_one_or_none()
    
    if user:
        return user
    
    # Create mock approver if doesn't exist
    village_result = await db.execute(select(Village).limit(1))
    village = village_result.scalar_one_or_none()
    
    if not village:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No villages found in database"
        )
    
    user = User(
        id="mock_approver",
        cognito_sub="mock_sub_approver",
        phone_number="+1234567890",
        name="Mock Approver",
        email="approver@test.com",
        role=UserRole.PANCHAYAT_MEMBER,
        village_id=village.id,
        is_active=True
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    return user


@router.get("/queue", response_model=ApprovalQueueResponse)
async def get_approval_queue(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get pending approval scenarios.
    
    Only accessible to Panchayat Members and Extension Officers.
    
    Returns:
        List of scenarios pending approval with key metrics
    """
    logger.info("Getting approval queue", user_id=current_user.id)
    
    # Check permissions
    if not current_user.can_approve_scenarios():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Panchayat Members and Extension Officers can access approval queue"
        )
    
    # Fetch pending scenarios
    result = await db.execute(
        select(Scenario)
        .where(Scenario.status == ScenarioStatus.PENDING_APPROVAL)
        .options(
            selectinload(Scenario.creator),
            selectinload(Scenario.village)
        )
        .order_by(Scenario.updated_at.desc())
    )
    scenarios = result.scalars().all()
    
    # Build summaries
    pending_scenarios = []
    for scenario in scenarios:
        # Determine validation status
        is_valid = True
        has_warnings = False
        
        if scenario.is_water_warning:
            has_warnings = True
        if scenario.gini_coefficient and scenario.gini_coefficient > 0.5:
            is_valid = False
        
        # Extract livelihood impacts
        marginal_impact = None
        landless_impact = None
        large_impact = None
        
        if scenario.livelihood_impacts:
            marginal_impact = scenario.livelihood_impacts.get("marginal_farmers")
            landless_impact = scenario.livelihood_impacts.get("landless_laborers")
            large_impact = scenario.livelihood_impacts.get("large_farmers")
        
        summary = PendingScenarioSummary(
            id=scenario.id,
            name=scenario.name,
            creator_id=scenario.creator_id,
            creator_name=scenario.creator.name,
            village_id=scenario.village_id,
            village_name=scenario.village.name,
            season=scenario.season.value,
            year=scenario.year,
            submitted_at=scenario.updated_at,
            projected_income_lakhs=scenario.projected_village_income_lakhs,
            water_sustainability_score=scenario.water_sustainability_score,
            gini_coefficient=scenario.gini_coefficient,
            marginal_farmers_impact=marginal_impact,
            landless_laborers_impact=landless_impact,
            large_farmers_impact=large_impact,
            is_valid=is_valid,
            has_warnings=has_warnings
        )
        pending_scenarios.append(summary)
    
    logger.info(f"Found {len(pending_scenarios)} pending scenarios")
    
    return ApprovalQueueResponse(
        pending_scenarios=pending_scenarios,
        total_count=len(pending_scenarios)
    )


@router.post("/{scenario_id}/submit")
async def submit_for_approval(
    scenario_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Submit scenario for approval.
    
    Changes scenario status from DRAFT to PENDING_APPROVAL.
    
    Args:
        scenario_id: Scenario identifier
        
    Returns:
        Updated scenario
    """
    logger.info("Submitting scenario for approval", scenario_id=scenario_id, user_id=current_user.id)
    
    # Fetch scenario
    result = await db.execute(
        select(Scenario).where(Scenario.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    
    # Check ownership
    if scenario.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the scenario creator can submit it for approval"
        )
    
    # Check status
    if scenario.status != ScenarioStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot submit scenario with status {scenario.status}. Only draft scenarios can be submitted."
        )
    
    # Check that scenario has been simulated
    if scenario.projected_village_income_lakhs == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Scenario must be simulated before submission"
        )
    
    # Update status
    scenario.status = ScenarioStatus.PENDING_APPROVAL
    
    await db.commit()
    await db.refresh(scenario)
    
    logger.info(f"Scenario {scenario_id} submitted for approval")
    
    return {"message": "Scenario submitted for approval", "scenario_id": scenario_id, "status": scenario.status.value}


@router.post("/{scenario_id}/approve")
async def approve_scenario(
    scenario_id: str,
    approval_data: ApprovalAction,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Approve scenario.
    
    Only accessible to Panchayat Members and Extension Officers.
    Changes scenario status to APPROVED.
    
    Args:
        scenario_id: Scenario identifier
        approval_data: Optional notes
        
    Returns:
        Success message
    """
    # Check permissions
    if not current_user.can_approve_scenarios():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Panchayat Members and Extension Officers can approve scenarios"
        )
    
    # Fetch scenario
    result = await db.execute(
        select(Scenario).where(Scenario.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    
    # Check status
    if scenario.status != ScenarioStatus.PENDING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve scenario with status {scenario.status}. Only pending scenarios can be approved."
        )
    
    # Update scenario status
    scenario.status = ScenarioStatus.APPROVED
    
    await db.commit()
    
    return {
        "message": "Scenario approved successfully",
        "scenario_id": scenario_id,
        "status": scenario.status.value
    }


@router.post("/{scenario_id}/reject")
async def reject_scenario(
    scenario_id: str,
    approval_data: ApprovalAction,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Reject scenario.
    
    Only accessible to Panchayat Members and Extension Officers.
    Changes scenario status to REJECTED.
    Rejection reason is mandatory.
    
    Args:
        scenario_id: Scenario identifier
        approval_data: Rejection reason (required) and optional notes
        
    Returns:
        Success message
    """
    # Check permissions
    if not current_user.can_approve_scenarios():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Panchayat Members and Extension Officers can reject scenarios"
        )
    
    # Validate rejection reason
    if not approval_data.rejection_reason:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rejection reason is required"
        )
    
    # Fetch scenario
    result = await db.execute(
        select(Scenario).where(Scenario.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    
    # Check status
    if scenario.status != ScenarioStatus.PENDING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject scenario with status {scenario.status}. Only pending scenarios can be rejected."
        )
    
    # Update scenario status
    scenario.status = ScenarioStatus.REJECTED
    
    await db.commit()
    
    return {
        "message": "Scenario rejected successfully",
        "scenario_id": scenario_id,
        "status": scenario.status.value,
        "rejection_reason": approval_data.rejection_reason
    }
