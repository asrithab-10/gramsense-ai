"""Groundwater data time-series model."""

from typing import Optional
from sqlalchemy import String, Float, Date, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class GroundwaterData(Base):
    """Monthly groundwater measurements (TimescaleDB hypertable)."""
    
    __tablename__ = "groundwater_data"
    
    # Composite primary key (village_id, date)
    village_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    date: Mapped[str] = mapped_column(Date, primary_key=True)
    
    # Groundwater measurements
    depth_meters: Mapped[float] = mapped_column(Float, nullable=False)
    water_table_elevation_m: Mapped[Optional[float]] = mapped_column(Float)
    
    # Measurement details
    measurement_method: Mapped[str] = mapped_column(String(50), nullable=False)
    # "manual_survey", "cgwb_station", "borewell_reading", "estimated"
    
    well_id: Mapped[Optional[str]] = mapped_column(String(50))
    well_type: Mapped[Optional[str]] = mapped_column(String(50))  # "observation_well", "borewell", "dug_well"
    
    # Data source and quality
    source: Mapped[str] = mapped_column(String(50), nullable=False)  # "CGWB", "manual", "extension_officer"
    measured_by: Mapped[Optional[str]] = mapped_column(String(200))  # Name of person/organization
    quality_flag: Mapped[str] = mapped_column(String(20), default="good")  # "good", "interpolated", "estimated"
    
    # Metadata
    notes: Mapped[Optional[str]] = mapped_column(String(500))
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON)
    
    __table_args__ = (
        Index("idx_groundwater_village_date", "village_id", "date"),
    )
    
    def __repr__(self) -> str:
        return f"<GroundwaterData(village={self.village_id}, date={self.date}, depth={self.depth_meters}m)>"
