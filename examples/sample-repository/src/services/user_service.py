from src.database.connection import get_db
from src.database.models import get_user_by_id

class UserService:
    def __init__(self):
        self.db = get_db()

    def get_profile(self, user_id: str):
        """Get user profile."""
        user = get_user_by_id(self.db, user_id)
        if not user:
            raise ValueError("User not found")
        return {"id": user.id, "username": user.username, "email": user.email}

    def update_profile(self, user_id: str, data: dict):
        """Update user profile."""
        user = get_user_by_id(self.db, user_id)
        if not user:
            raise ValueError("User not found")
        if "email" in data:
            user.email = data["email"]
        return True

    def list_users(self):
        """List all users."""
        return [{"id": u.id, "username": u.username} for u in self.db.data.get("users", [])]
