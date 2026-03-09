"""Scenario model."""

from typing import Optional
from datetime import datetime
from sqlalchemy import String, Float, Integer, JSON, ForeignKey, Enum as SQLEnum, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from uuid import UUID
from .base import Base, TimestampMixin


class ScenarioStatus(str, enum.Enum):
    """Scenario status enumeration."""
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


class Season(str, enum.Enum):
    """Cropping season enumeration."""
    KHARIF = "kharif"  # Monsoon season (June-October)
    RABI = "rabi"  # Winter season (November-March)


class Scenario(Base, TimestampMixin):
    """Scenario definition and predictions model."""
    
    __tablename__ = "scenarios"
    
    # Primary key
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    
    # Foreign keys
    village_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("villages.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    creator_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Basic information
    name: Mapped[Optional[str]] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    # Temporal context
    season: Mapped[Season] = mapped_column(
        SQLEnum(Season, name="season"),
        nullable=False
    )
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Status
    status: Mapped[ScenarioStatus] = mapped_column(
        SQLEnum(ScenarioStatus, name="scenario_status"),
        nullable=False,
        default=ScenarioStatus.DRAFT,
        index=True
    )
    
    # Predictions - Water
    total_water_consumption_ml: Mapped[Optional[float]] = mapped_column(Float)
    water_budget_ml: Mapped[Optional[float]] = mapped_column(Float)
    water_sustainability_score: Mapped[Optional[float]] = mapped_column(Float)
    is_water_warning: Mapped[bool] = mapped_column(Boolean, default=False)
    water_warning_message: Mapped[Optional[str]] = mapped_column(Text)
    
    # Predictions - Yields (JSON: {crop_name: yield_tons})
    expected_yields: Mapped[Optional[dict]] = mapped_column(JSON)
    
    # Predictions - Income
    projected_village_income_lakhs: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Predictions - Groundwater
    end_season_groundwater_depth_m: Mapped[Optional[float]] = mapped_column(Float)
    
    # Predictions - Livelihood impacts (JSON: {category: income_change_pct})
    livelihood_impacts: Mapped[Optional[dict]] = mapped_column(JSON)
    # Example: {"marginal_farmers": 5.2, "landless_laborers": -3.1, "large_farmers": 8.5}
    
    # Scores and metrics
    community_resilience_score: Mapped[Optional[float]] = mapped_column(Float)
    crop_diversity_index: Mapped[Optional[float]] = mapped_column(Float)
    gini_coefficient: Mapped[Optional[float]] = mapped_column(Float)
    environmental_sustainability_score: Mapped[Optional[float]] = mapped_column(Float)
    
    # Confidence scores (JSON: {metric: confidence_0_to_100})
    confidence_scores: Mapped[Optional[dict]] = mapped_column(JSON)
    # Example: {"yield": 78.5, "water": 82.3, "income": 71.2}
    
    # Data sources and model versions
    data_sources: Mapped[Optional[dict]] = mapped_column(JSON)
    # Example: [{"name": "IMD", "last_updated": "2024-01-15"}, ...]
    model_versions: Mapped[Optional[dict]] = mapped_column(JSON)
    # Example: {"yield_model": "v2.3", "water_model": "v1.8", "income_model": "v2.1"}
    
    # Explanations
    explanation_text: Mapped[Optional[str]] = mapped_column(Text)
    top_factors: Mapped[Optional[dict]] = mapped_column(JSON)
    # Example: [{"factor": "Good rainfall", "importance": 45}, ...]
    
    # Badges and warnings
    badges: Mapped[Optional[dict]] = mapped_column(JSON)
    # Example: ["Water Sustainable", "High Inequality"]
    
    # Relationships
    village: Mapped["Village"] = relationship("Village", back_populates="scenarios")
    creator: Mapped["User"] = relationship(
        "User",
        back_populates="scenarios",
        foreign_keys=[creator_id]
    )
    crop_allocations: Mapped[list["CropAllocation"]] = relationship(
        "CropAllocation",
        back_populates="scenario",
        cascade="all, delete-orphan"
    )
    approvals: Mapped[list["Approval"]] = relationship(
        "Approval",
        back_populates="scenario",
        cascade="all, delete-orphan"
    )
    conversations: Mapped[list["ConversationHistory"]] = relationship(
        "ConversationHistory",
        back_populates="scenario",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Scenario(id={self.id}, village_id={self.village_id}, status={self.status})>"
