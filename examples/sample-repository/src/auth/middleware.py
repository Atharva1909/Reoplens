from functools import wraps
from src.auth.service import validate_token

def get_current_user(token: str):
    """Get current user from token."""
    return validate_token(token)

def auth_required(func):
    """Decorator to require authentication."""
    @wraps(func)
    def wrapper(request, *args, **kwargs):
        token = request.get("headers", {}).get("Authorization")
        if not token:
            raise ValueError("Missing token")
        token = token.replace("Bearer ", "")
        user_data = get_current_user(token)
        request["user"] = user_data
        return func(request, *args, **kwargs)
    return wrapper
