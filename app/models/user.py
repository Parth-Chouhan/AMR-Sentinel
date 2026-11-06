"""
app/models/user.py
==================
User ORM model with role-based access control definitions.
"""

from enum import Enum
from typing import List, TYPE_CHECKING
import uuid
from sqlalchemy import Boolean, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.membership import LaboratoryMembership


class UserRole(str, Enum):
    """System authorization roles for users."""
    GLOBAL_ADMIN = "GLOBAL_ADMIN"
    NETWORK_EPIDEMIOLOGIST = "NETWORK_EPIDEMIOLOGIST"
    LAB_DIRECTOR = "LAB_DIRECTOR"
    LAB_TECHNICIAN = "LAB_TECHNICIAN"


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Platform user account tied to an organization and assigned laboratories."""

    __tablename__ = "users"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=UserRole.LAB_TECHNICIAN.value,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", back_populates="users")
    memberships: Mapped[List["LaboratoryMembership"]] = relationship(
        "LaboratoryMembership",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"

