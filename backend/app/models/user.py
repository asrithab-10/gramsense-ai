"""User model."""

from typing import Optional
from sqlalchemy import String, Boolean, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from .base import Base, TimestampMixin


class UserRole(str, enum.Enum):
    """User role enumeration."""
    FARMER = "farmer"
    PANCHAYAT_MEMBER = "panchayat_member"
    EXTENSION_OFFICER = "extension_officer"
    ADMIN = "admin"


class User(Base, TimestampMixin):
    """User account and profile model."""
    
    __tablename__ = "users"
    
    # Primary key
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    
    # Cognito integration
    cognito_sub: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    
    # Basic information
    phone_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(200), unique=True)
    
    # Role and permissions
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, name="user_role"),
        nullable=False,
        default=UserRole.FARMER
    )
    
    # Village association
    village_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("villages.id", ondelete="CASCADE"),
        nullable=False
    )
    
    # Preferences
    language_preference: Mapped[str] = mapped_column(
        String(5),
        default="en",
        nullable=False
    )
    
    # Consent tracking
    data_collection_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    data_usage_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_timestamp: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Account status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Relationships
    village: Mapped["Village"] = relationship("Village", back_populates="users")
    scenarios: Mapped[list["Scenario"]] = relationship(
        "Scenario",
        back_populates="creator",
        foreign_keys="Scenario.creator_id"
    )
    approvals: Mapped[list["Approval"]] = relationship(
        "Approval",
        back_populates="approver",
        foreign_keys="Approval.approver_id"
    )
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    conversations: Mapped[list["ConversationHistory"]] = relationship(
        "ConversationHistory",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    voice_preference: Mapped["VoicePreference"] = relationship(
        "VoicePreference",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, name={self.name}, role={self.role})>"
    
    def can_approve_scenarios(self) -> bool:
        """Check if user has permission to approve scenarios."""
        return self.role in [UserRole.PANCHAYAT_MEMBER, UserRole.EXTENSION_OFFICER, UserRole.ADMIN]
