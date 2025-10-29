from pydantic import BaseModel
import os
from datetime import timedelta


class Settings(BaseModel):
	secret_key: str = os.getenv("SECRET_KEY", "pamir-secret-key-2024")
	jwt_algorithm: str = "HS256"
	access_token_expires: timedelta = timedelta(minutes=int(os.getenv("ACCESS_TOKEN_MINUTES", "60")))


settings = Settings()


