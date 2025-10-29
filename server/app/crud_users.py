from typing import List, Optional
from sqlalchemy.orm import Session
from .models import User, Role
from .security import get_password_hash, verify_password


def get_user_by_username(db: Session, username: str) -> Optional[User]:
	return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
	return db.query(User).filter(User.email == email).first()


def get_user(db: Session, user_id: int) -> Optional[User]:
	return db.query(User).filter(User.id == user_id).first()


def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
	return db.query(User).offset(skip).limit(limit).all()


def create_user(db: Session, *, username: str, email: str, password: str, role: str = "user") -> User:
	user = User(
		username=username,
		email=email,
		password_hash=get_password_hash(password),
		role=Role(role),
	)
	db.add(user)
	db.commit()
	db.refresh(user)
	return user


def update_user(db: Session, user: User, *, username: Optional[str], email: Optional[str], role: Optional[str], password: Optional[str]) -> User:
	if username is not None:
		user.username = username
	if email is not None:
		user.email = email
	if role is not None:
		user.role = Role(role)
	if password is not None:
		user.password_hash = get_password_hash(password)
	db.commit()
	db.refresh(user)
	return user


def delete_user(db: Session, user: User) -> None:
	db.delete(user)
	db.commit()


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
	user = get_user_by_username(db, username)
	if not user:
		return None
	if not verify_password(password, user.password_hash):
		return None
	return user


