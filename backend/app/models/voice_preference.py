"""Voice preference model for user voice settings."""

from sqlalchemy import Column, Integer, String, Boolean, Float, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin


class VoicePreference(Base, TimestampMixin):
    """User voice settings and preferences."""
    
    __tablename__ = "voice_preferences"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    preferred_language: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    voice_input_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    voice_output_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    speech_speed: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    offline_models_downloaded: Mapped[dict] = mapped_column(JSON, nullable=True)  # List of downloaded language codes
    
    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="voice_preference")
    
    def __repr__(self) -> str:
        return f"<VoicePreference(id={self.id}, user_id={self.user_id}, preferred_language={self.preferred_language})>"
