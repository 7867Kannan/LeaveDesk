import os

from dotenv import load_dotenv


# Load environment variables from .env
load_dotenv()


# JWT configuration
SECRET_KEY = os.getenv("SECRET_KEY")

ALGORITHM = os.getenv("ALGORITHM", "HS256")

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )
except ValueError:
    raise ValueError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be a valid integer"
    )


# Validate configuration
if not SECRET_KEY:
    raise ValueError("SECRET_KEY is missing from .env")

if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise ValueError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be greater than zero"
    )