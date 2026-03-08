"""Pydantic schemas for approval endpoints."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ApprovalAction(BaseModel):
    """Schema for approval/rejection action."""
    notes: Optional[str] = Field(None, description="Optional notes from approver")
    rejection_reason: Optional[str] = Field(None, description="Required for rejection")


class ApprovalResponse(BaseModel):
    """Schema for approval record response."""
    id: int
    scenario_id: str
    approver_id: str
    approver_name: str
    action: str
    notes: Optional[str]
    rejection_reason: Optional[str]
    timestamp: datetime
    
    class Config:
        from_attributes = True


class PendingScenarioSummary(BaseModel):
    """Summary of a scenario in the approval queue."""
    id: str
    name: Optional[str]
    creator_id: str
    creator_name: str
    village_id: str
    village_name: str
    season: str
    year: int
    submitted_at: datetime
    
    # Key metrics
    projected_income_lakhs: float
    water_sustainability_score: Optional[float]
    gini_coefficient: Optional[float]
    
    # Livelihood impacts
    marginal_farmers_impact: Optional[float]
    landless_laborers_impact: Optional[float]
    large_farmers_impact: Optional[float]
    
    # Validation
    is_valid: bool
    has_warnings: bool


class ApprovalQueueResponse(BaseModel):
    """Response for approval queue."""
    pending_scenarios: List[PendingScenarioSummary]
    total_count: int
