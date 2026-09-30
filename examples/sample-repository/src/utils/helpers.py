import uuid
from datetime import datetime

def format_response(data, status: int, message: str) -> dict:
    """Format standard API response."""
    return {
        "status": status,
        "message": message,
        "data": data
    }

def calculate_total(prices: list) -> float:
    """Calculate sum of prices."""
    return sum(prices)

def generate_id() -> str:
    """Generate a unique ID."""
    return str(uuid.uuid4())

def format_datetime(dt: datetime) -> str:
    """Format datetime to ISO string."""
    return dt.isoformat()
