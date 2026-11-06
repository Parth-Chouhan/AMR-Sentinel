"""
app/models/membership.py
========================
LaboratoryMembership associative model mapping users to laboratory permissions.
"""

from typing import TYPE_CHECKING
import uuid
from sqlalchemy import ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.laboratory import Laboratory


class LaboratoryPermission(str):
    READ_ONLY = "READ_ONLY"
    INGEST_DATA = "INGEST_DATA"
    MANAGE_ALERTS = "MANAGE_ALERTS"
    ADMIN = "ADMIN"


class LaboratoryMembership(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    User assignment to a specific laboratory with granular permission levels.
    Enforces unique user-laboratory membership pairs.
    """

    __tablename__ = "laboratory_memberships"
    __table_args__ = (
        UniqueConstraint("user_id", "laboratory_id", name="uq_user_laboratory_membership"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    laboratory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("laboratories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    permission_level: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="READ_ONLY",
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="memberships")
    laboratory: Mapped["Laboratory"] = relationship("Laboratory", back_populates="memberships")

    def __repr__(self) -> str:
        return f"<LaboratoryMembership(user_id={self.user_id}, lab_id={self.laboratory_id}, perm={self.permission_level})>"

