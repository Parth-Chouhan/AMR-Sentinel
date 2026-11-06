"""
app/models/organization.py
==========================
Organization ORM model representing healthcare systems or surveillance authorities.
"""

from typing import List, TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.laboratory import Laboratory


class Organization(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Healthcare network, hospital group, or regional surveillance authority
    that manages one or more diagnostic laboratories and user accounts.
    """

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    country_code: Mapped[str] = mapped_column(String(3), nullable=False)  # ISO 3166-1 alpha-3

    # Relationships
    users: Mapped[List["User"]] = relationship(
        "User",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    laboratories: Mapped[List["Laboratory"]] = relationship(
        "Laboratory",
        back_populates="organization",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, code={self.code}, name={self.name})>"

