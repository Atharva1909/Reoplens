import re

def validate_email(email: str) -> bool:
    """Validate email format."""
    return bool(re.match(r"^[^@]+@[^@]+\.[^@]+$", email))

def validate_password(password: str) -> bool:
    """Validate password strength."""
    return len(password) >= 8

def validate_product_data(data: dict) -> tuple:
    """Validate product data."""
    if "name" not in data or not data["name"]:
        return False, "Name is required"
    if "price" not in data or data["price"] <= 0:
        return False, "Price must be positive"
    return True, ""

def sanitize_input(text: str) -> str:
    """Sanitize input string."""
    return text.strip().replace("<", "&lt;").replace(">", "&gt;")
