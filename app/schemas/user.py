"""
app/schemas/user.py
===================
Pydantic schemas for User entity.
Strict rule: Never return password hashes in responses.
"""

from datetime import datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole
from app.schemas.laboratory import LaboratoryMembershipResponse


class UserBase(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    role: str = Field(default=UserRole.LAB_TECHNICIAN.value)
    is_active: bool = Field(default=True)


class UserCreate(UserBase):
    organization_id: uuid.UUID
    password: str = Field(..., min_length=8, max_length=72, description="User password (8-72 characters conforming to bcrypt limits)")


class UserResponse(UserBase):
    id: uuid.UUID
    organization_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserWithMembershipsResponse(UserResponse):
    memberships: List[LaboratoryMembershipResponse] = []

    model_config = ConfigDict(from_attributes=True)

