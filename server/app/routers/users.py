from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..deps import get_db, require_admin
from ..schemas import UserCreate, UserUpdate, UserOut
from ..crud_users import get_user, get_users, create_user, update_user, delete_user


router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserOut)
def create_user_route(payload: UserCreate, db: Session = Depends(get_db)):
	return create_user(db, username=payload.username, email=payload.email, password=payload.password, role=payload.role)


@router.get("", response_model=List[UserOut], dependencies=[Depends(require_admin)])
def list_users(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
	return get_users(db, skip=skip, limit=limit)


@router.get("/{user_id}", response_model=UserOut, dependencies=[Depends(require_admin)])
def get_user_route(user_id: int, db: Session = Depends(get_db)):
	user = get_user(db, user_id)
	if not user:
		raise HTTPException(status_code=404, detail="User not found")
	return user


@router.put("/{user_id}", response_model=UserOut, dependencies=[Depends(require_admin)])
def update_user_route(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
	user = get_user(db, user_id)
	if not user:
		raise HTTPException(status_code=404, detail="User not found")
	return update_user(db, user, username=payload.username, email=payload.email, role=payload.role, password=payload.password)


@router.delete("/{user_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_user_route(user_id: int, db: Session = Depends(get_db)):
	user = get_user(db, user_id)
	if not user:
		raise HTTPException(status_code=404, detail="User not found")
	delete_user(db, user)
	return None


