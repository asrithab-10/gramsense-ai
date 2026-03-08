"""Weather data time-series model."""

from typing import Optional
from sqlalchemy import String, Float, Date, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class WeatherData(Base):
    """Daily weather observations (TimescaleDB hypertable)."""
    
    __tablename__ = "weather_data"
    
    # Composite primary key (village_id, date)
    village_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    date: Mapped[str] = mapped_column(Date, primary_key=True)
    
    # Weather measurements
    rainfall_mm: Mapped[Optional[float]] = mapped_column(Float)
    min_temperature_c: Mapped[Optional[float]] = mapped_column(Float)
    max_temperature_c: Mapped[Optional[float]] = mapped_column(Float)
    avg_temperature_c: Mapped[Optional[float]] = mapped_column(Float)
    humidity_pct: Mapped[Optional[float]] = mapped_column(Float)
    wind_speed_kmh: Mapped[Optional[float]] = mapped_column(Float)
    solar_radiation: Mapped[Optional[float]] = mapped_column(Float)
    
    # Data source and quality
    source: Mapped[str] = mapped_column(String(50), nullable=False)  # "IMD", "manual", etc.
    station_id: Mapped[Optional[str]] = mapped_column(String(50))
    distance_km: Mapped[Optional[float]] = mapped_column(Float)  # Distance from village to station
    quality_flag: Mapped[str] = mapped_column(String(20), default="good")  # "good", "interpolated", "estimated"
    
    # Metadata
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON)  # Store original API response
    
    __table_args__ = (
        Index("idx_weather_village_date", "village_id", "date"),
    )
    
    def __repr__(self) -> str:
        return f"<WeatherData(village={self.village_id}, date={self.date}, rainfall={self.rainfall_mm}mm)>"
