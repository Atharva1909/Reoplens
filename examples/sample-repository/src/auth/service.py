import hashlib
from datetime import datetime, timedelta
from src.database.models import get_user_by_username, create_user
from src.database.connection import get_db

def hash_password(password: str) -> str:
    """Hash a password using SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against a hash."""
    return hash_password(password) == hashed

def login_user(username: str, password: str) -> dict:
    """Login user and return token."""
    db = get_db()
    user = get_user_by_username(db, username)
    if not user:
        raise ValueError("User not found")
    if not verify_password(password, user.password_hash):
        raise ValueError("Invalid password")
    
    token = f"token-{user.id}-{datetime.now().timestamp()}"
    return {"token": token, "user_id": user.id}

def register_user(username: str, email: str, password: str) -> dict:
    """Register a new user."""
    db = get_db()
    hashed = hash_password(password)
    user = create_user(db, username, email, hashed)
    return {"user_id": user.id, "username": user.username}

def validate_token(token: str) -> dict:
    """Validate a token and return token data."""
    if not token.startswith("token-"):
        raise ValueError("Invalid token format")
    parts = token.split("-")
    if len(parts) < 3:
        raise ValueError("Malformed token")
    return {"user_id": parts[1], "expires_at": float(parts[2]) + 3600}
