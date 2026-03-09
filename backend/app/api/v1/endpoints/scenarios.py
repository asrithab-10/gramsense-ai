"""Scenario endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid

from app.core.logging import get_logger
from app.core.database import get_db
from app.models.scenario import Scenario, ScenarioStatus
from app.models.crop_allocation import CropAllocation
from app.models.village import Village
from app.api.v1.schemas.scenario import (
    ScenarioCreate,
    ScenarioUpdate,
    ScenarioResponse,
)
from app.api.v1.schemas.comparison import (
    ComparisonRequest,
    ComparisonResponse,
    ScenarioSummary,
    MetricComparison,
)
from app.services.scenario_simulation_service import get_simulation_service

logger = get_logger(__name__)
router = APIRouter()


@router.get("/", response_model=List[ScenarioResponse])
async def list_scenarios(
    db: AsyncSession = Depends(get_db),
    village_id: str = None,
    limit: int = 50
):
    """List all scenarios.
    
    Args:
        db: Database session
        village_id: Optional village ID to filter scenarios
        limit: Maximum number of scenarios to return
        
    Returns:
        List of scenarios
    """
    logger.info(f"Listing scenarios (village_id={village_id})")
    
    from sqlalchemy.orm import selectinload
    
    query = select(Scenario).options(
        selectinload(Scenario.crop_allocations),
        selectinload(Scenario.village)
    )
    
    # Filter by village if provided
    if village_id:
        query = query.where(Scenario.village_id == village_id)
    
    query = query.order_by(Scenario.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    scenarios = result.scalars().all()
    
    # Manually construct responses to avoid detached instance issues
    from app.api.v1.schemas.scenario import ScenarioResponse, CropAllocationResponse, VillageInfo
    
    return [
        ScenarioResponse(
            id=scenario.id,
            village_id=scenario.village_id,
            creator_id=scenario.creator_id,
            name=scenario.name,
            description=scenario.description,
            season=scenario.season,
            year=scenario.year,
            status=scenario.status,
            village=VillageInfo(
                id=scenario.village.id,
                name=scenario.village.name,
                state=scenario.village.state,
                district=scenario.village.district
            ) if scenario.village else None,
            total_water_consumption_ml=scenario.total_water_consumption_ml,
            water_budget_ml=scenario.water_budget_ml,
            water_sustainability_score=scenario.water_sustainability_score,
            is_water_warning=scenario.is_water_warning,
            water_warning_message=scenario.water_warning_message,
            expected_yields=scenario.expected_yields,
            projected_village_income_lakhs=scenario.projected_village_income_lakhs,
            end_season_groundwater_depth_m=scenario.end_season_groundwater_depth_m,
            livelihood_impacts=scenario.livelihood_impacts,
            community_resilience_score=scenario.community_resilience_score,
            crop_diversity_index=scenario.crop_diversity_index,
            gini_coefficient=scenario.gini_coefficient,
            environmental_sustainability_score=scenario.environmental_sustainability_score,
            confidence_scores=scenario.confidence_scores,
            data_sources=scenario.data_sources,
            model_versions=scenario.model_versions,
            explanation_text=scenario.explanation_text,
            top_factors=scenario.top_factors,
            badges=scenario.badges,
            created_at=scenario.created_at,
            updated_at=scenario.updated_at,
            crop_allocations=[
                CropAllocationResponse(
                    id=alloc.id,
                    crop_id=alloc.crop_id,
                    crop_name=alloc.crop_name,
                    area_hectares=alloc.area_hectares,
                    predicted_yield_tons=alloc.predicted_yield_tons,
                    predicted_water_consumption_ml=alloc.predicted_water_consumption_ml,
                    predicted_income_lakhs=alloc.predicted_income_lakhs,
                    labor_person_days=alloc.labor_person_days
                )
                for alloc in scenario.crop_allocations
            ]
        )
        for scenario in scenarios
    ]


@router.post("/", response_model=ScenarioResponse, status_code=status.HTTP_201_CREATED)
async def create_scenario(
    scenario_data: ScenarioCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new scenario.
    
    Args:
        scenario_data: Scenario creation data
        db: Database session
    
    Returns:
        Created scenario
    """
    try:
        logger.info(f"Creating scenario for village_id={scenario_data.village_id}")
        
        # Verify village exists
        village_result = await db.execute(
            select(Village).where(Village.id == scenario_data.village_id)
        )
        village = village_result.scalar_one_or_none()
        
        if not village:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Village {scenario_data.village_id} not found"
            )
        
        # Validate total area doesn't exceed village cultivated area
        total_area = sum(alloc.area_hectares for alloc in scenario_data.crop_allocations)
        if total_area > village.cultivated_area_hectares:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Total crop area ({total_area:.2f} ha) cannot exceed village cultivated area ({village.cultivated_area_hectares:.2f} ha)"
            )
        
        # Create scenario
        scenario_id = f"scn_{uuid.uuid4().hex[:12]}"
        scenario = Scenario(
            id=scenario_id,
            village_id=scenario_data.village_id,
            creator_id=scenario_data.creator_id,
            name=scenario_data.name,
            description=scenario_data.description,
            season=scenario_data.season,
            year=scenario_data.year,
            status=ScenarioStatus.DRAFT,
            projected_village_income_lakhs=0.0,
            is_water_warning=False,
        )
        
        db.add(scenario)
        await db.flush()  # Flush to get the scenario ID
        
        # Create crop allocations
        for alloc_data in scenario_data.crop_allocations:
            allocation = CropAllocation(
                scenario_id=scenario_id,
                crop_id=alloc_data.crop_id,
                crop_name=alloc_data.crop_name,
                area_hectares=alloc_data.area_hectares,
                predicted_yield_tons=0.0,
                predicted_water_consumption_ml=0.0,
                predicted_income_lakhs=0.0,
                labor_person_days=0.0,
            )
            db.add(allocation)
        
        await db.commit()
        await db.refresh(scenario)
        
        logger.info(f"Scenario created: {scenario_id}")
        
        # Manually construct response to avoid detached instance issues
        from app.api.v1.schemas.scenario import ScenarioResponse, CropAllocationResponse, VillageInfo
        
        # Fetch crop allocations
        crop_allocs_result = await db.execute(
            select(CropAllocation).where(CropAllocation.scenario_id == scenario_id)
        )
        crop_allocs = crop_allocs_result.scalars().all()
        
        return ScenarioResponse(
            id=scenario.id,
            village_id=scenario.village_id,
            creator_id=scenario.creator_id,
            name=scenario.name,
            description=scenario.description,
            season=scenario.season,
            year=scenario.year,
            status=scenario.status,
            village=VillageInfo(
                id=village.id,
                name=village.name,
                state=village.state,
                district=village.district
            ),
            total_water_consumption_ml=scenario.total_water_consumption_ml,
            water_budget_ml=scenario.water_budget_ml,
            water_sustainability_score=scenario.water_sustainability_score,
            is_water_warning=scenario.is_water_warning,
            water_warning_message=scenario.water_warning_message,
            expected_yields=scenario.expected_yields,
            projected_village_income_lakhs=scenario.projected_village_income_lakhs,
            end_season_groundwater_depth_m=scenario.end_season_groundwater_depth_m,
            livelihood_impacts=scenario.livelihood_impacts,
            community_resilience_score=scenario.community_resilience_score,
            crop_diversity_index=scenario.crop_diversity_index,
            gini_coefficient=scenario.gini_coefficient,
            environmental_sustainability_score=scenario.environmental_sustainability_score,
            confidence_scores=scenario.confidence_scores,
            data_sources=scenario.data_sources,
            model_versions=scenario.model_versions,
            explanation_text=scenario.explanation_text,
            top_factors=scenario.top_factors,
            badges=scenario.badges,
            created_at=scenario.created_at,
            updated_at=scenario.updated_at,
            crop_allocations=[
                CropAllocationResponse(
                    id=alloc.id,
                    crop_id=alloc.crop_id,
                    crop_name=alloc.crop_name,
                    area_hectares=alloc.area_hectares,
                    predicted_yield_tons=alloc.predicted_yield_tons,
                    predicted_water_consumption_ml=alloc.predicted_water_consumption_ml,
                    predicted_income_lakhs=alloc.predicted_income_lakhs,
                    labor_person_days=alloc.labor_person_days
                )
                for alloc in crop_allocs
            ]
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating scenario: {str(e)}", exc_info=True)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create scenario: {str(e)}"
        )


@router.get("/{scenario_id}", response_model=ScenarioResponse)
async def get_scenario(
    scenario_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get scenario details.
    
    Args:
        scenario_id: Scenario identifier
        db: Database session
        
    Returns:
        Scenario details
    """
    logger.info(f"Getting scenario: {scenario_id}")
    
    from sqlalchemy.orm import selectinload
    
    result = await db.execute(
        select(Scenario)
        .where(Scenario.id == scenario_id)
        .options(
            selectinload(Scenario.crop_allocations),
            selectinload(Scenario.village)
        )
    )
    scenario = result.scalar_one_or_none()
    
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    
    # Manually construct response to avoid detached instance issues
    from app.api.v1.schemas.scenario import ScenarioResponse, CropAllocationResponse, VillageInfo
    
    return ScenarioResponse(
        id=scenario.id,
        village_id=scenario.village_id,
        creator_id=scenario.creator_id,
        name=scenario.name,
        description=scenario.description,
        season=scenario.season,
        year=scenario.year,
        status=scenario.status,
        village=VillageInfo(
            id=scenario.village.id,
            name=scenario.village.name,
            state=scenario.village.state,
            district=scenario.village.district
        ) if scenario.village else None,
        total_water_consumption_ml=scenario.total_water_consumption_ml,
        water_budget_ml=scenario.water_budget_ml,
        water_sustainability_score=scenario.water_sustainability_score,
        is_water_warning=scenario.is_water_warning,
        water_warning_message=scenario.water_warning_message,
        expected_yields=scenario.expected_yields,
        projected_village_income_lakhs=scenario.projected_village_income_lakhs,
        end_season_groundwater_depth_m=scenario.end_season_groundwater_depth_m,
        livelihood_impacts=scenario.livelihood_impacts,
        community_resilience_score=scenario.community_resilience_score,
        crop_diversity_index=scenario.crop_diversity_index,
        gini_coefficient=scenario.gini_coefficient,
        environmental_sustainability_score=scenario.environmental_sustainability_score,
        confidence_scores=scenario.confidence_scores,
        data_sources=scenario.data_sources,
        model_versions=scenario.model_versions,
        explanation_text=scenario.explanation_text,
        top_factors=scenario.top_factors,
        badges=scenario.badges,
        created_at=scenario.created_at,
        updated_at=scenario.updated_at,
        crop_allocations=[
            CropAllocationResponse(
                id=alloc.id,
                crop_id=alloc.crop_id,
                crop_name=alloc.crop_name,
                area_hectares=alloc.area_hectares,
                predicted_yield_tons=alloc.predicted_yield_tons,
                predicted_water_consumption_ml=alloc.predicted_water_consumption_ml,
                predicted_income_lakhs=alloc.predicted_income_lakhs,
                labor_person_days=alloc.labor_person_days
            )
            for alloc in scenario.crop_allocations
        ]
    )


@router.put("/{scenario_id}", response_model=ScenarioResponse)
async def update_scenario(
    scenario_id: str,
    scenario_data: ScenarioUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update scenario (only allowed for draft scenarios).
    
    Args:
        scenario_id: Scenario identifier
        scenario_data: Updated scenario data
        db: Database session
        
    Returns:
        Updated scenario
    """
    logger.info(f"Updating scenario: {scenario_id}")
    
    result = await db.execute(
        select(Scenario).where(Scenario.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    
    # Only allow updates to draft scenarios
    if scenario.status != ScenarioStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot update scenario with status {scenario.status}. Only draft scenarios can be updated."
        )
    
    # Update basic fields
    if scenario_data.name is not None:
        scenario.name = scenario_data.name
    if scenario_data.description is not None:
        scenario.description = scenario_data.description
    
    # Update crop allocations if provided
    if scenario_data.crop_allocations is not None:
        # Get village to validate total area
        village_result = await db.execute(
            select(Village).where(Village.id == scenario.village_id)
        )
        village = village_result.scalar_one()
        
        # Validate total area
        total_area = sum(alloc.area_hectares for alloc in scenario_data.crop_allocations)
        if abs(total_area - village.total_area_hectares) > 0.01:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Total crop area ({total_area:.2f} ha) must equal village area ({village.total_area_hectares:.2f} ha)"
            )
        
        # Delete existing allocations
        await db.execute(
            select(CropAllocation).where(CropAllocation.scenario_id == scenario_id)
        )
        for alloc in scenario.crop_allocations:
            await db.delete(alloc)
        
        # Create new allocations
        for alloc_data in scenario_data.crop_allocations:
            allocation = CropAllocation(
                scenario_id=scenario_id,
                crop_id=alloc_data.crop_id,
                crop_name=alloc_data.crop_name,
                area_hectares=alloc_data.area_hectares,
                predicted_yield_tons=0.0,
                predicted_water_consumption_ml=0.0,
                predicted_income_lakhs=0.0,
                labor_person_days=0.0,
            )
            db.add(allocation)
    
    await db.commit()
    await db.refresh(scenario)
    
    logger.info(f"Scenario updated: {scenario_id}")
    return scenario


@router.delete("/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scenario(
    scenario_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a scenario.
    
    Args:
        scenario_id: Scenario identifier
        db: Database session
        
    Returns:
        No content
    """
    logger.info(f"Deleting scenario: {scenario_id}")
    
    result = await db.execute(
        select(Scenario).where(Scenario.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    
    # Delete the scenario (crop allocations will be deleted via cascade)
    await db.delete(scenario)
    await db.commit()
    
    logger.info(f"Scenario deleted: {scenario_id}")
    return None



@router.post("/{scenario_id}/simulate", response_model=ScenarioResponse)
async def simulate_scenario(
    scenario_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Trigger scenario simulation.
    
    Runs the complete simulation workflow:
    1. Fetch village data
    2. Call ML prediction models
    3. Run livelihood impact model
    4. Calculate water budget
    5. Validate constraints
    6. Generate explanations
    
    Args:
        scenario_id: Scenario identifier
        db: Database session
        
    Returns:
        Scenario with simulation results
    """
    logger.info(f"Simulating scenario: {scenario_id}")
    
    from sqlalchemy.orm import selectinload
    
    # Fetch scenario with relationships
    result = await db.execute(
        select(Scenario)
        .where(Scenario.id == scenario_id)
        .options(
            selectinload(Scenario.crop_allocations),
            selectinload(Scenario.village)
        )
    )
    scenario = result.scalar_one_or_none()
    
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    
    # Only simulate draft scenarios
    if scenario.status != ScenarioStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot simulate scenario with status {scenario.status}. Only draft scenarios can be simulated."
        )
    
    # Prepare village data
    village = scenario.village
    village_data = {
        "id": village.id,
        "name": village.name,
        "total_area_hectares": village.total_area_hectares,
        "cultivated_area_hectares": village.cultivated_area_hectares,
        "soil_properties": village.soil_properties or {},
        "marginal_farmers_count": village.marginal_farmers_count or 50,
        "landless_laborers_count": village.landless_laborers_count or 30,
        "large_farmers_count": village.large_farmers_count or 20,
        "current_groundwater_depth_m": village.current_groundwater_depth_m,
    }
    
    # Prepare crop allocations
    crop_allocations = [
        {
            "crop_id": alloc.crop_id,
            "crop_name": alloc.crop_name,
            "area_hectares": alloc.area_hectares
        }
        for alloc in scenario.crop_allocations
    ]
    
    # Run simulation
    simulation_service = get_simulation_service(mode="LOCAL")
    
    try:
        simulation_result = await simulation_service.simulate_scenario(
            village_data=village_data,
            crop_allocations=crop_allocations,
            season=scenario.season.value,
            year=scenario.year
        )
    except Exception as e:
        logger.error(f"Simulation failed for scenario {scenario_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation failed: {str(e)}"
        )
    
    # Update scenario with results
    scenario.total_water_consumption_ml = simulation_result.total_water_consumption_ml
    scenario.water_budget_ml = simulation_result.water_budget_ml
    scenario.water_sustainability_score = simulation_result.water_sustainability_score
    scenario.is_water_warning = simulation_result.is_water_warning
    scenario.water_warning_message = simulation_result.water_warning_message
    
    scenario.projected_village_income_lakhs = simulation_result.projected_village_income_lakhs
    scenario.expected_yields = simulation_result.expected_yields
    
    scenario.livelihood_impacts = simulation_result.livelihood_impacts
    scenario.gini_coefficient = simulation_result.gini_coefficient
    
    # Store calculated metrics
    scenario.crop_diversity_index = getattr(simulation_result, 'crop_diversity_index', None)
    scenario.community_resilience_score = getattr(simulation_result, 'labor_demand_score', None)
    scenario.environmental_sustainability_score = getattr(simulation_result, 'water_availability_score', None)
    
    scenario.explanation_text = simulation_result.explanation_text
    scenario.top_factors = simulation_result.top_factors
    scenario.confidence_scores = simulation_result.confidence_scores
    
    scenario.data_sources = simulation_result.data_sources
    scenario.model_versions = simulation_result.model_versions
    
    # Update crop allocations with predictions
    for crop_pred in simulation_result.crop_predictions:
        for alloc in scenario.crop_allocations:
            if alloc.crop_id == crop_pred.crop_id:
                alloc.predicted_yield_tons = crop_pred.predicted_yield_tons
                alloc.predicted_water_consumption_ml = crop_pred.predicted_water_ml
                alloc.predicted_income_lakhs = crop_pred.predicted_income_lakhs
                alloc.labor_person_days = crop_pred.labor_person_days
                break
    
    await db.commit()
    await db.refresh(scenario)
    
    logger.info(
        f"Simulation complete: scenario_id={scenario_id}, "
        f"income={simulation_result.projected_village_income_lakhs:.2f}, "
        f"water_score={simulation_result.water_sustainability_score:.2f}, "
        f"is_valid={simulation_result.is_valid}"
    )
    
    return scenario


@router.post("/{scenario_id}/submit", response_model=ScenarioResponse)
async def submit_scenario_for_approval(
    scenario_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Submit a scenario for approval.
    
    Changes scenario status from 'draft' to 'pending_approval'.
    Only draft scenarios can be submitted.
    
    Args:
        scenario_id: ID of the scenario to submit
        db: Database session
        
    Returns:
        Updated scenario with pending_approval status
    """
    logger.info(f"Submitting scenario for approval: {scenario_id}")
    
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
    
    # Check if scenario is in draft status
    if scenario.status != ScenarioStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only draft scenarios can be submitted. Current status: {scenario.status.value}"
        )
    
    # Check if scenario has been simulated
    if not scenario.projected_village_income_lakhs:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Scenario must be simulated before submission"
        )
    
    # Update status to pending_approval
    scenario.status = ScenarioStatus.PENDING_APPROVAL
    await db.commit()
    await db.refresh(scenario)
    
    logger.info(f"Scenario {scenario_id} submitted for approval")
    
    return scenario


@router.post("/compare", response_model=ComparisonResponse)
async def compare_scenarios(
    comparison_request: ComparisonRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Compare multiple scenarios side-by-side.
    
    Compares 2-5 scenarios across key metrics:
    - Total village income
    - Water consumption and sustainability
    - Livelihood impacts by household category
    - Equity (Gini coefficient)
    - Constraint compliance
    
    Args:
        comparison_request: List of scenario IDs to compare
        db: Database session
        
    Returns:
        Comparison results with metrics and recommendations
    """
    logger.info(f"Comparing scenarios: {comparison_request.scenario_ids}")
    
    from sqlalchemy.orm import selectinload
    
    # Fetch all scenarios
    result = await db.execute(
        select(Scenario)
        .where(Scenario.id.in_(comparison_request.scenario_ids))
        .options(selectinload(Scenario.crop_allocations))
    )
    scenarios = result.scalars().all()
    
    if len(scenarios) != len(comparison_request.scenario_ids):
        found_ids = {s.id for s in scenarios}
        missing_ids = set(comparison_request.scenario_ids) - found_ids
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenarios not found: {', '.join(missing_ids)}"
        )
    
    # Check that all scenarios have been simulated
    unsimulated = [s.id for s in scenarios if s.projected_village_income_lakhs == 0]
    if unsimulated:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Scenarios must be simulated before comparison. Unsimulated: {', '.join(unsimulated)}"
        )
    
    # Create scenario summaries
    scenario_summaries = []
    for scenario in scenarios:
        # Count violations (simple heuristic based on warnings)
        violation_count = 0
        if scenario.is_water_warning:
            violation_count += 1
        if scenario.gini_coefficient and scenario.gini_coefficient > 0.5:
            violation_count += 1
        
        is_valid = violation_count == 0
        
        summary = ScenarioSummary(
            id=scenario.id,
            name=scenario.name,
            status=scenario.status.value,
            projected_income_lakhs=scenario.projected_village_income_lakhs,
            water_consumption_ml=scenario.total_water_consumption_ml or 0,
            water_sustainability_score=scenario.water_sustainability_score or 0,
            gini_coefficient=scenario.gini_coefficient,
            marginal_farmers_impact=scenario.livelihood_impacts.get("marginal_farmers") if scenario.livelihood_impacts else None,
            landless_laborers_impact=scenario.livelihood_impacts.get("landless_laborers") if scenario.livelihood_impacts else None,
            large_farmers_impact=scenario.livelihood_impacts.get("large_farmers") if scenario.livelihood_impacts else None,
            crop_allocations=[
                {
                    "crop_name": alloc.crop_name,
                    "area_hectares": alloc.area_hectares
                }
                for alloc in scenario.crop_allocations
            ] if scenario.crop_allocations else [],
            is_valid=is_valid,
            violation_count=violation_count
        )
        scenario_summaries.append(summary)
    
    # Compare metrics
    comparisons = []
    
    # 1. Income comparison
    income_values = {s.id: s.projected_income_lakhs for s in scenario_summaries}
    best_income_id = max(income_values, key=income_values.get)
    comparisons.append(MetricComparison(
        metric_name="Total Village Income",
        unit="lakhs INR",
        values=income_values,
        best_scenario_id=best_income_id,
        best_value=income_values[best_income_id],
        explanation=f"Highest income scenario generates ₹{income_values[best_income_id]:.2f} lakhs"
    ))
    
    # 2. Water sustainability comparison
    water_values = {s.id: s.water_sustainability_score for s in scenario_summaries}
    best_water_id = max(water_values, key=water_values.get)
    comparisons.append(MetricComparison(
        metric_name="Water Sustainability",
        unit="score (0-1)",
        values=water_values,
        best_scenario_id=best_water_id,
        best_value=water_values[best_water_id],
        explanation=f"Most water-sustainable scenario scores {water_values[best_water_id]:.1%}"
    ))
    
    # 3. Equity comparison (lower Gini is better)
    gini_values = {s.id: s.gini_coefficient for s in scenario_summaries if s.gini_coefficient is not None}
    if gini_values:
        best_equity_id = min(gini_values, key=gini_values.get)
        comparisons.append(MetricComparison(
            metric_name="Income Equality",
            unit="Gini coefficient",
            values=gini_values,
            best_scenario_id=best_equity_id,
            best_value=gini_values[best_equity_id],
            explanation=f"Most equitable scenario has Gini = {gini_values[best_equity_id]:.3f}"
        ))
    
    # 4. Marginal farmers impact comparison
    marginal_values = {s.id: s.marginal_farmers_impact for s in scenario_summaries if s.marginal_farmers_impact is not None}
    if marginal_values:
        best_marginal_id = max(marginal_values, key=marginal_values.get)
        comparisons.append(MetricComparison(
            metric_name="Marginal Farmers Impact",
            unit="% change",
            values=marginal_values,
            best_scenario_id=best_marginal_id,
            best_value=marginal_values[best_marginal_id],
            explanation=f"Best for marginal farmers: {marginal_values[best_marginal_id]:+.1f}% income change"
        ))
    
    # Generate recommendation
    recommendation = _generate_recommendation(scenario_summaries, comparisons)
    
    # Generate summary
    summary = _generate_comparison_summary(scenario_summaries, comparisons)
    
    logger.info(f"Comparison complete for {len(scenarios)} scenarios")
    
    return ComparisonResponse(
        scenarios=scenario_summaries,
        comparisons=comparisons,
        recommendation=recommendation,
        summary=summary
    )


def _generate_recommendation(
    scenarios: List[ScenarioSummary],
    comparisons: List[MetricComparison]
) -> str:
    """Generate a recommendation based on comparison results."""
    
    # Find scenarios that are valid (no violations)
    valid_scenarios = [s for s in scenarios if s.is_valid]
    
    if not valid_scenarios:
        return "⚠️ None of the scenarios meet all constraints. Consider revising crop allocations to improve water sustainability and equity."
    
    if len(valid_scenarios) == 1:
        scenario = valid_scenarios[0]
        return f"✅ Recommended: {scenario.name or scenario.id} - Only scenario meeting all constraints with ₹{scenario.projected_income_lakhs:.2f}L income."
    
    # Multiple valid scenarios - recommend based on income
    best_valid = max(valid_scenarios, key=lambda s: s.projected_income_lakhs)
    return f"✅ Recommended: {best_valid.name or best_valid.id} - Highest income (₹{best_valid.projected_income_lakhs:.2f}L) among valid scenarios."


def _generate_comparison_summary(
    scenarios: List[ScenarioSummary],
    comparisons: List[MetricComparison]
) -> str:
    """Generate a text summary of the comparison."""
    
    parts = []
    parts.append(f"Comparing {len(scenarios)} scenarios:")
    
    # Income range
    incomes = [s.projected_income_lakhs for s in scenarios]
    parts.append(f"Income ranges from ₹{min(incomes):.2f}L to ₹{max(incomes):.2f}L.")
    
    # Water sustainability
    water_scores = [s.water_sustainability_score for s in scenarios]
    if all(w >= 0.9 for w in water_scores):
        parts.append("All scenarios are water-sustainable.")
    else:
        parts.append(f"Water sustainability varies from {min(water_scores):.0%} to {max(water_scores):.0%}.")
    
    # Validity
    valid_count = sum(1 for s in scenarios if s.is_valid)
    if valid_count == len(scenarios):
        parts.append("All scenarios meet constraints.")
    elif valid_count == 0:
        parts.append("No scenarios meet all constraints.")
    else:
        parts.append(f"{valid_count} of {len(scenarios)} scenarios meet all constraints.")
    
    return " ".join(parts)
