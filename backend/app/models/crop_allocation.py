"""Crop allocation model."""

from sqlalchemy import String, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin


class CropAllocation(Base, TimestampMixin):
    """Crop allocation details for a scenario."""
    
    __tablename__ = "crop_allocations"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Foreign key
    scenario_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("scenarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Crop information
    crop_id: Mapped[str] = mapped_column(String(50), nullable=False)
    crop_name: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Allocation
    area_hectares: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Predictions for this crop
    predicted_yield_tons: Mapped[float] = mapped_column(Float, default=0.0)
    predicted_water_consumption_ml: Mapped[float] = mapped_column(Float, default=0.0)
    predicted_income_lakhs: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Labor requirements
    labor_person_days: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Relationship
    scenario: Mapped["Scenario"] = relationship(
        "Scenario",
        back_populates="crop_allocations"
    )
    
    def __repr__(self) -> str:
        return f"<CropAllocation(crop={self.crop_name}, area={self.area_hectares}ha)>"
