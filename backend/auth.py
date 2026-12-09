import base64
import hashlib
import hmac
import json
import secrets
from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Base, engine, get_db
import models
from auth_models import User

ROOT = Path(__file__).resolve().parent
SECRET = (ROOT / ".auth_secret").read_text().strip()

Base.metadata.create_all(bind=engine)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
security = HTTPBearer(auto_error=False)


class SignupData(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: str = "staff"


class LoginData(BaseModel):
    email: str
    password: str


def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), 310000
    )
    return f"{salt}${hashed.hex()}"


def verify_password(password, stored):
    try:
        salt, expected = stored.split("$")
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), 310000
        ).hex()
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def create_token(user):
    now = datetime.now(timezone.utc)
    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = b64(json.dumps({
        "sub": user.id,
        "role": user.role,
        "exp": int((now + timedelta(hours=12)).timestamp())
    }).encode())

    message = f"{header}.{payload}"
    signature = b64(
        hmac.new(SECRET.encode(), message.encode(), hashlib.sha256).digest()
    )
    return f"{message}.{signature}"


def public_user(user):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    if not credentials:
        raise HTTPException(status_code=401, detail="Login required")

    try:
        header, payload, signature = credentials.credentials.split(".")
        message = f"{header}.{payload}"

        expected = b64(
            hmac.new(SECRET.encode(), message.encode(), hashlib.sha256).digest()
        )

        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid signature")

        decoded = json.loads(
            base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        )

        if decoded["exp"] < int(datetime.now(timezone.utc).timestamp()):
            raise ValueError("Expired token")

        user = db.query(User).filter(
            User.id == decoded["sub"],
            User.is_active == True
        ).first()

        if not user:
            raise ValueError("User unavailable")

        return user

    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired login")


def require_admin(user=Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


def require_staff(user=Depends(get_current_user)):
    if user.role != "staff":
        raise HTTPException(status_code=403, detail="Staff access required")
    return user


@router.post("/signup")
def signup(data: SignupData, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    name = data.full_name.strip()
    role = data.role.lower().strip()

    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Enter a valid email")

    if not name:
        raise HTTPException(status_code=400, detail="Name is required")

    if role not in ["admin", "staff"]:
        raise HTTPException(status_code=400, detail="Invalid role")

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        full_name=name,
        email=email,
        password_hash=hash_password(data.password),
        role=role
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "message": "Account created successfully",
        "access_token": create_token(user),
        "token_type": "bearer",
        "user": public_user(user)
    }


@router.post("/login")
def login(data: LoginData, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    return {
        "message": "Login successful",
        "access_token": create_token(user),
        "token_type": "bearer",
        "user": public_user(user)
    }


@router.get("/me")
def me(user=Depends(get_current_user)):
    return public_user(user)
