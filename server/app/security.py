from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
from jose import jwt
from .core.config import settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, password_hash: str) -> bool:
	return pwd_context.verify(plain_password, password_hash)


def get_password_hash(password: str) -> str:
	return pwd_context.hash(password)


def create_access_token(subject: str) -> str:
	expire = datetime.now(timezone.utc) + settings.access_token_expires
	to_encode = {"exp": expire, "sub": subject}
	return jwt.encode(to_encode, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
	return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])


