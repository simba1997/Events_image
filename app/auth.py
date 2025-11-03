from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import os
import random
from dotenv import load_dotenv

from app.database import get_db
from app.models import User

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))
OTP_EXPIRY_MINUTES = int(os.getenv("OTP_EXPIRY_MINUTES", "10"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()


def generate_otp() -> str:
    """Generate a 6-digit OTP"""
    return str(random.randint(100000, 999999))


def send_otp(phone: Optional[str] = None, email: Optional[str] = None, code: str = ""):
    """
    Send OTP via phone or email (local development mode - prints to console)
    In production, integrate with Twilio/SendGrid
    """
    if phone:
        print(f"\n{'='*50}")
        print(f"📱 OTP for {phone}: {code}")
        print(f"{'='*50}\n")
    if email:
        print(f"\n{'='*50}")
        print(f"📧 OTP for {email}: {code}")
        print(f"{'='*50}\n")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> dict:
    """Verify JWT token and return payload"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Dependency to get current authenticated user"""
    token = credentials.credentials
    payload = verify_token(token)
    user_id: str = payload.get("sub")

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user


def verify_otp(db: Session, phone: Optional[str], email: Optional[str], code: str) -> Optional[User]:
    """Verify OTP code and return user if valid"""
    query = db.query(User)

    if phone:
        query = query.filter(User.phone == phone)
    elif email:
        query = query.filter(User.email == email)
    else:
        return None

    user = query.first()

    if not user or not user.otp_code or not user.otp_created_at:
        return None

    # Check if OTP is expired
    expiry_time = user.otp_created_at + timedelta(minutes=OTP_EXPIRY_MINUTES)
    if datetime.utcnow() > expiry_time:
        return None

    # Check if OTP matches
    if user.otp_code != code:
        return None

    # Clear OTP after successful verification
    user.otp_code = None
    user.otp_created_at = None
    db.commit()

    return user
