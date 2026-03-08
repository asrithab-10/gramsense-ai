"""Approval workflow model."""

from typing import Optional
from sqlalchemy import String, ForeignKey, Text, DateTime, func, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from .base import Base


class Approval(Base):
    """Approval workflow audit trail."""
    
    __tablename__ = "approvals"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Foreign keys
    scenario_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("scenarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    approver_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Approval details
    action: Mapped[str] = mapped_column(String(20), nullable=False)  # "approved" or "rejected"
    notes: Mapped[Optional[str]] = mapped_column(Text)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)
    
    # Timestamp
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    
    # Relationships
    scenario: Mapped["Scenario"] = relationship("Scenario", back_populates="approvals")
    approver: Mapped["User"] = relationship(
        "User",
        back_populates="approvals",
        foreign_keys=[approver_id]
    )
    
    def __repr__(self) -> str:
        return f"<Approval(scenario_id={self.scenario_id}, action={self.action})>"
