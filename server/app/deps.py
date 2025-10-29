from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError
from .db import SessionLocal
from .security import decode_token
from .models import User, Role


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_db():
	db = SessionLocal()
	try:
		yield db
	finally:
		db.close()


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
	credentials_error = HTTPException(
		status_code=status.HTTP_401_UNAUTHORIZED,
		detail="Could not validate credentials",
		headers={"WWW-Authenticate": "Bearer"},
	)
	try:
		payload = decode_token(token)
		username: str = payload.get("sub")
		if username is None:
			raise credentials_error
	except JWTError:
		raise credentials_error

	user = db.query(User).filter(User.username == username).first()
	if user is None:
		raise credentials_error
	return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
	# Support both enum and string, depending on ORM config
	if isinstance(current_user.role, str):
		is_admin = current_user.role == "admin"
	else:
		is_admin = current_user.role == Role.admin
	if not is_admin:
		raise HTTPException(status_code=403, detail="Admin privileges required")
	return current_user


