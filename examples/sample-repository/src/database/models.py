from datetime import datetime
from src.utils.helpers import generate_id

class User:
    def __init__(self, id, username, email, password_hash):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.created_at = datetime.now()

class Session:
    def __init__(self, id, user_id, token, expires_at):
        self.id = id
        self.user_id = user_id
        self.token = token
        self.expires_at = expires_at

class Product:
    def __init__(self, id, name, description, price, created_by):
        self.id = id
        self.name = name
        self.description = description
        self.price = price
        self.created_by = created_by

def get_user_by_username(db, username: str):
    """Get user by username."""
    for u in db.data.get("users", []):
        if u.username == username:
            return u
    return None

def create_user(db, username: str, email: str, password_hash: str):
    """Create a new user."""
    user = User(generate_id(), username, email, password_hash)
    db.data.setdefault("users", []).append(user)
    return user

def get_user_by_id(db, user_id: str):
    """Get user by ID."""
    for u in db.data.get("users", []):
        if u.id == user_id:
            return u
    return None
