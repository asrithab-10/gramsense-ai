"""Price data time-series model."""

from typing import Optional
from sqlalchemy import String, Float, Date, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class PriceData(Base):
    """Daily crop price data (TimescaleDB hypertable)."""
    
    __tablename__ = "price_data"
    
    # Composite primary key (village_id, crop_id, date)
    village_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    crop_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    date: Mapped[str] = mapped_column(Date, primary_key=True)
    
    # Price information
    price_inr_per_quintal: Mapped[float] = mapped_column(Float, nullable=False)
    price_7day_avg: Mapped[Optional[float]] = mapped_column(Float)
    price_30day_avg: Mapped[Optional[float]] = mapped_column(Float)
    
    # Market information
    mandi_name: Mapped[str] = mapped_column(String(200), nullable=False)
    mandi_id: Mapped[Optional[str]] = mapped_column(String(50))
    distance_km: Mapped[Optional[float]] = mapped_column(Float)  # Distance from village to mandi
    
    # Data source and quality
    source: Mapped[str] = mapped_column(String(50), nullable=False)  # "AGMARKNET", "manual", etc.
    quality_flag: Mapped[str] = mapped_column(String(20), default="good")  # "good", "interpolated", "estimated"
    
    # Metadata
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON)  # Store original API response
    
    __table_args__ = (
        Index("idx_price_village_crop_date", "village_id", "crop_id", "date"),
        Index("idx_price_crop_date", "crop_id", "date"),
    )
    
    def __repr__(self) -> str:
        return f"<PriceData(village={self.village_id}, crop={self.crop_id}, date={self.date}, price={self.price_inr_per_quintal})>"
