"""Pydantic schemas for scenario comparison."""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any


class ComparisonRequest(BaseModel):
    """Request schema for comparing scenarios."""
    scenario_ids: List[str] = Field(..., min_length=2, max_length=5, description="List of scenario IDs to compare (2-5 scenarios)")


class ScenarioSummary(BaseModel):
    """Summary of a scenario for comparison."""
    id: str
    name: Optional[str]
    status: str
    
    # Key metrics
    projected_income_lakhs: float
    water_consumption_ml: float
    water_sustainability_score: float
    gini_coefficient: Optional[float]
    
    # Livelihood impacts
    marginal_farmers_impact: Optional[float]
    landless_laborers_impact: Optional[float]
    large_farmers_impact: Optional[float]
    
    # Crop allocations
    crop_allocations: Optional[List[Dict[str, Any]]]
    
    # Validation
    is_valid: bool
    violation_count: int


class MetricComparison(BaseModel):
    """Comparison of a specific metric across scenarios."""
    metric_name: str
    unit: str
    values: Dict[str, float]  # {scenario_id: value}
    best_scenario_id: str
    best_value: float
    explanation: str


class ComparisonResponse(BaseModel):
    """Response schema for scenario comparison."""
    scenarios: List[ScenarioSummary]
    comparisons: List[MetricComparison]
    recommendation: Optional[str]
    summary: str
