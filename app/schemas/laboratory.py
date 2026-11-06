"""
app/schemas/laboratory.py
=========================
Pydantic schemas for Laboratory and LaboratoryMembership entities.
"""

from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field


class LaboratoryBase(BaseModel):
    lab_code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=255)
    facility_type: str = Field(default="HOSPITAL_CLINICAL", max_length=50)
    country: str = Field(..., min_length=2, max_length=100)
    subregion: Optional[str] = Field(default=None, max_length=100)
    city: Optional[str] = Field(default=None, max_length=100)
    is_active: bool = Field(default=True)


class LaboratoryCreate(LaboratoryBase):
    organization_id: Optional[uuid.UUID] = None  # If omitted, assigned from current user's organization


class LaboratoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    facility_type: Optional[str] = Field(default=None, max_length=50)
    country: Optional[str] = Field(default=None, min_length=2, max_length=100)
    subregion: Optional[str] = Field(default=None, max_length=100)
    city: Optional[str] = Field(default=None, max_length=100)
    is_active: Optional[bool] = None


class LaboratoryResponse(LaboratoryBase):
    id: uuid.UUID
    organization_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LaboratoryMembershipCreate(BaseModel):
    user_id: uuid.UUID
    laboratory_id: uuid.UUID
    permission_level: str = Field(default="READ_ONLY", max_length=50)


class LaboratoryMembershipResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    laboratory_id: uuid.UUID
    permission_level: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

