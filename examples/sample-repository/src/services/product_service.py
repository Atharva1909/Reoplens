from src.database.connection import get_db
from src.database.models import Product
from src.utils.helpers import generate_id

class ProductService:
    def __init__(self):
        self.db = get_db()

    def create_product(self, name: str, description: str, price: float, user_id: str):
        """Create a product."""
        product = Product(generate_id(), name, description, price, user_id)
        self.db.data.setdefault("products", []).append(product)
        return product

    def get_product(self, product_id: str):
        """Get product by ID."""
        for p in self.db.data.get("products", []):
            if p.id == product_id:
                return p
        return None

    def list_products(self):
        """List all products."""
        return self.db.data.get("products", [])

    def calculate_total(self, product_ids: list):
        """Calculate total price of products."""
        total = 0.0
        for pid in product_ids:
            p = self.get_product(pid)
            if p:
                total += p.price
        return total
