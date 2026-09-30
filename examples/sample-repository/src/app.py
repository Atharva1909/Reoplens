from src.api.routes import handle_login, handle_register, handle_get_profile, handle_list_products, handle_create_product
from src.database.connection import get_db
from src.utils.logger import setup_logger

logger = setup_logger("app")

class Application:
    def __init__(self):
        self.routes = {}
        self.db = get_db()

    def setup(self):
        """Setup the application."""
        logger.info("Setting up application...")
        self.register_routes()
        self.db.connect()

    def register_routes(self):
        """Register API routes."""
        self.routes = {
            "POST /login": handle_login,
            "POST /register": handle_register,
            "GET /profile": handle_get_profile,
            "GET /products": handle_list_products,
            "POST /products": handle_create_product
        }
        logger.info(f"Registered {len(self.routes)} routes")

    def start(self):
        """Start the application."""
        logger.info("Application started")
        return True

def create_app() -> Application:
    """Create an application instance."""
    app = Application()
    app.setup()
    return app

if __name__ == "__main__":
    app = create_app()
    app.start()
