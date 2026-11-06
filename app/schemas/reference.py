"""
app/schemas/reference.py
========================
Pydantic schemas for microbiology reference entities:
organisms, antibiotics, testing methods, and standards.
"""

from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field


class OrganismBase(BaseModel):
    tax_id: Optional[int] = None
    organism_group: str = Field(..., min_length=2, max_length=100)
    scientific_name: str = Field(..., min_length=2, max_length=255)
    genus: str = Field(..., min_length=2, max_length=100)
    species: str = Field(..., min_length=2, max_length=100)
    subspecies_or_serotype: Optional[str] = Field(default=None, max_length=100)


class OrganismCreate(OrganismBase):
    pass


class OrganismResponse(OrganismBase):
    id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AntibioticBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    code: str = Field(..., min_length=2, max_length=20)
    drug_class: str = Field(..., min_length=2, max_length=100)
    atc_code: Optional[str] = Field(default=None, max_length=20)


class AntibioticCreate(AntibioticBase):
    pass


class AntibioticResponse(AntibioticBase):
    id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TestingMethodBase(BaseModel):
    method_type: str = Field(..., max_length=50)
    platform_name: str = Field(..., min_length=2, max_length=100)
    manufacturer: Optional[str] = Field(default=None, max_length=100)


class TestingMethodCreate(TestingMethodBase):
    pass


class TestingMethodResponse(TestingMethodBase):
    id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TestingStandardBase(BaseModel):
    standard_organization: str = Field(..., max_length=50)
    edition_version: str = Field(..., min_length=2, max_length=50)
    publication_year: int = Field(..., ge=1900, le=2100)


class TestingStandardCreate(TestingStandardBase):
    pass


class TestingStandardResponse(TestingStandardBase):
    id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
