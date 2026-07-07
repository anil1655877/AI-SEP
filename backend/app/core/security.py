import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, List
from jose import JWTError, jwt
import bcrypt
from app.core.config import settings
from app.core.exceptions import UnauthenticatedException

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies plain-text password matches hashed signature using bcrypt."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    """Generates secure salted hash using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Generates short-lived JWT access token.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Generates long-lived JWT refresh token.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        
    to_encode.update({"exp": expire, "type": "refresh", "jti": uuid.uuid4().hex})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Dict[str, Any]:
    """
    Decodes token, asserting expiration claims and signature integrity.
    Raises UnauthenticatedException if invalid.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        raise UnauthenticatedException("Token signature verification failed or token expired.")

# ----------------------------------------------------
# Multi-Factor Authentication Helpers
# ----------------------------------------------------
import pyotp
import secrets

def generate_totp_secret() -> str:
    """Generates a random base32 TOTP secret."""
    return pyotp.random_base32()

def get_totp_uri(secret: str, email: str) -> str:
    """Generates a dynamic provisioning URI for authenticator QR codes."""
    return pyotp.totp.TOTP(secret).provisioning_uri(
        name=email,
        issuer_name="AI-SEP Enterprise Platform"
    )

def verify_totp_code(secret: str, code: str) -> bool:
    """Validates the 6-digit TOTP verification code (allowing standard clock skew)."""
    totp = pyotp.totp.TOTP(secret)
    # Allow 1 step (30 seconds) of clock skew in past/future
    return totp.verify(code, valid_window=1)

def generate_backup_recovery_codes(count: int = 8) -> List[str]:
    """Generates cryptographically random 8-character numeric-alphabetic backup codes."""
    codes = []
    for _ in range(count):
        # 4 bytes hex = 8 characters
        codes.append(secrets.token_hex(4).upper())
    return codes

