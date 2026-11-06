"""
app/api/v1/users.py
===================
User management and profile inspection endpoints.
"""

from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.user import UserWithMembershipsResponse

router = APIRouter()


@router.get(
    "/me",
    response_model=UserWithMembershipsResponse,
    summary="Get Current Authenticated User Profile",
)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Return the profile details and laboratory memberships of the authenticated user.
    """
    return current_user
