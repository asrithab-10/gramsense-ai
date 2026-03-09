"""Pydantic schemas for scenario endpoints."""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


class Season(str, Enum):
    """Cropping season."""
    KHARIF = "kharif"
    RABI = "rabi"


class ScenarioStatus(str, Enum):
    """Scenario status."""
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


class CropAllocationInput(BaseModel):
    """Crop allocation input for scenario creation."""
    crop_id: str = Field(..., description="Crop identifier")
    crop_name: str = Field(..., description="Crop name")
    area_hectares: float = Field(..., gt=0, description="Area in hectares")


class ScenarioCreate(BaseModel):
    """Schema for creating a new scenario."""
    village_id: str = Field(..., description="Village identifier")
    creator_id: str = Field(..., description="User ID of creator")
    name: Optional[str] = Field(None, max_length=200, description="Scenario name")
    description: Optional[str] = Field(None, description="Scenario description")
    season: Season = Field(..., description="Cropping season")
    year: int = Field(..., ge=2020, le=2100, description="Year")
    crop_allocations: List[CropAllocationInput] = Field(..., min_length=1, description="Crop allocations")
    
    @field_validator('crop_allocations')
    @classmethod
    def validate_allocations(cls, v):
        """Validate that crop allocations are not empty."""
        if not v:
            raise ValueError("At least one crop allocation is required")
        return v


class ScenarioUpdate(BaseModel):
    """Schema for updating a scenario."""
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None)
    crop_allocations: Optional[List[CropAllocationInput]] = None


class CropAllocationResponse(BaseModel):
    """Crop allocation response."""
    id: int
    crop_id: str
    crop_name: str
    area_hectares: float
    predicted_yield_tons: float
    predicted_water_consumption_ml: float
    predicted_income_lakhs: float
    labor_person_days: float
    
    class Config:
        from_attributes = True


class VillageInfo(BaseModel):
    """Village information for scenario response."""
    id: str
    name: str
    state: str
    district: str
    
    class Config:
        from_attributes = True


class ScenarioResponse(BaseModel):
    """Schema for scenario response."""
    id: str
    village_id: str
    creator_id: str
    name: Optional[str]
    description: Optional[str]
    season: Season
    year: int
    status: ScenarioStatus
    village: Optional[VillageInfo] = None
    
    # Predictions
    total_water_consumption_ml: Optional[float]
    water_budget_ml: Optional[float]
    water_sustainability_score: Optional[float]
    is_water_warning: bool
    water_warning_message: Optional[str]
    expected_yields: Optional[Dict[str, float]]
    projected_village_income_lakhs: float
    end_season_groundwater_depth_m: Optional[float]
    livelihood_impacts: Optional[Dict[str, float]]
    
    # Scores
    community_resilience_score: Optional[float]
    crop_diversity_index: Optional[float]
    gini_coefficient: Optional[float]
    environmental_sustainability_score: Optional[float]
    confidence_scores: Optional[Dict[str, float]]
    
    # Metadata
    data_sources: Optional[List[Dict]]
    model_versions: Optional[Dict]
    explanation_text: Optional[str]
    top_factors: Optional[List[Dict]]
    badges: Optional[Dict]
    
    # Timestamps
    created_at: datetime
    updated_at: datetime
    
    # Relationships
    crop_allocations: List[CropAllocationResponse] = []
    
    class Config:
        from_attributes = True
