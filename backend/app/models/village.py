"""Village model."""

from typing import Optional
from sqlalchemy import String, Float, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin


class Village(Base, TimestampMixin):
    """Village master data model."""
    
    __tablename__ = "villages"
    
    # Primary key
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    
    # Basic information
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False)
    block: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Geographic data
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Agricultural data
    total_area_hectares: Mapped[float] = mapped_column(Float, nullable=False)
    cultivated_area_hectares: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Soil properties (JSON for flexibility)
    soil_properties: Mapped[Optional[dict]] = mapped_column(JSON)
    # Example: {"ph": 7.2, "organic_carbon_pct": 0.5, "texture": "loamy"}
    
    # Demographics
    total_households: Mapped[Optional[int]] = mapped_column(Integer)
    marginal_farmers_count: Mapped[Optional[int]] = mapped_column(Integer)  # < 2 ha
    landless_laborers_count: Mapped[Optional[int]] = mapped_column(Integer)
    large_farmers_count: Mapped[Optional[int]] = mapped_column(Integer)  # > 5 ha
    
    # Water resources
    current_groundwater_depth_m: Mapped[Optional[float]] = mapped_column(Float)
    groundwater_last_measured: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Configuration
    language_preference: Mapped[str] = mapped_column(
        String(5),
        default="en",
        nullable=False
    )
    preferred_units: Mapped[Optional[dict]] = mapped_column(JSON)
    # Example: {"area": "hectares", "water": "million_liters"}
    
    # Relationships
    scenarios: Mapped[list["Scenario"]] = relationship(
        "Scenario",
        back_populates="village",
        cascade="all, delete-orphan"
    )
    users: Mapped[list["User"]] = relationship(
        "User",
        back_populates="village",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Village(id={self.id}, name={self.name}, district={self.district})>"
