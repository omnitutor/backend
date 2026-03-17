from fastapi import APIRouter, Depends, HTTPException, status
from typing import Annotated
from uuid import UUID

from app.models.schemas import UserCreate, UserUpdate, UserPublic
from app.services.database import SupabaseService
from app.dependencies import get_supabase_service

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: UserCreate,
    db: Annotated[SupabaseService, Depends(get_supabase_service)]
):
    """Create a new user."""
    user_data = user_in.model_dump()
    user = await db.create_user(user_data)
    if not user:
        raise HTTPException(status_code=400, detail="User could not be created")
    return user

@router.get("/{user_id}", response_model=UserPublic)
async def get_user(
    user_id: UUID,
    db: Annotated[SupabaseService, Depends(get_supabase_service)]
):
    """Get a user by ID."""
    user = await db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.patch("/{user_id}", response_model=UserPublic)
async def update_user(
    user_id: UUID,
    user_in: UserUpdate,
    db: Annotated[SupabaseService, Depends(get_supabase_service)]
):
    """Update a user's details."""
    user_data = user_in.model_dump(exclude_unset=True)
    user = await db.update_user(user_id, user_data)
    if not user:
        raise HTTPException(status_code=404, detail="User not found or update failed")
    return user

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    db: Annotated[SupabaseService, Depends(get_supabase_service)]
):
    """Delete a user."""
    success = await db.delete_user(user_id)
    if not success:
        raise HTTPException(status_code=404, detail="User not found or deletion failed")
    return
