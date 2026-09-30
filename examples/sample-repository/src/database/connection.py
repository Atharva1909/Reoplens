class DatabaseConnection:
    def __init__(self):
        self.connected = False
        self.data = {"users": [], "products": []}

    def connect(self):
        """Connect to database."""
        self.connected = True
        print("Connected to DB")

    def disconnect(self):
        """Disconnect from database."""
        self.connected = False
        print("Disconnected from DB")

    def execute(self, query: str, params: dict = None):
        """Execute a query."""
        if not self.connected:
            raise Exception("Database not connected")
        return []

_db_instance = DatabaseConnection()

def get_db() -> DatabaseConnection:
    """Factory to get database connection."""
    if not _db_instance.connected:
        _db_instance.connect()
    return _db_instance
