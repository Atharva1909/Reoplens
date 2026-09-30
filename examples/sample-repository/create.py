import os

base_dir = r"c:\Users\athar\OneDrive\Desktop\Reoplens\examples\sample-repository"

files = {
    "src/__init__.py": "",
    "src/auth/__init__.py": "",
    "src/database/__init__.py": "",
    "src/services/__init__.py": "",
    "src/api/__init__.py": "",
    "src/utils/__init__.py": "",
    "src/auth/service.py": """\
import hashlib
from datetime import datetime, timedelta
from src.database.models import get_user_by_username, create_user
from src.database.connection import get_db

def hash_password(password: str) -> str:
    \"\"\"Hash a password using SHA-256.\"\"\"
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    \"\"\"Verify a password against a hash.\"\"\"
    return hash_password(password) == hashed

def login_user(username: str, password: str) -> dict:
    \"\"\"Login user and return token.\"\"\"
    db = get_db()
    user = get_user_by_username(db, username)
    if not user:
        raise ValueError("User not found")
    if not verify_password(password, user.password_hash):
        raise ValueError("Invalid password")
    
    token = f"token-{user.id}-{datetime.now().timestamp()}"
    return {"token": token, "user_id": user.id}

def register_user(username: str, email: str, password: str) -> dict:
    \"\"\"Register a new user.\"\"\"
    db = get_db()
    hashed = hash_password(password)
    user = create_user(db, username, email, hashed)
    return {"user_id": user.id, "username": user.username}

def validate_token(token: str) -> dict:
    \"\"\"Validate a token and return token data.\"\"\"
    if not token.startswith("token-"):
        raise ValueError("Invalid token format")
    parts = token.split("-")
    if len(parts) < 3:
        raise ValueError("Malformed token")
    return {"user_id": parts[1], "expires_at": float(parts[2]) + 3600}
""",
    "src/auth/middleware.py": """\
from functools import wraps
from src.auth.service import validate_token

def get_current_user(token: str):
    \"\"\"Get current user from token.\"\"\"
    return validate_token(token)

def auth_required(func):
    \"\"\"Decorator to require authentication.\"\"\"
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
""",
    "src/database/connection.py": """\
class DatabaseConnection:
    def __init__(self):
        self.connected = False
        self.data = {"users": [], "products": []}

    def connect(self):
        \"\"\"Connect to database.\"\"\"
        self.connected = True
        print("Connected to DB")

    def disconnect(self):
        \"\"\"Disconnect from database.\"\"\"
        self.connected = False
        print("Disconnected from DB")

    def execute(self, query: str, params: dict = None):
        \"\"\"Execute a query.\"\"\"
        if not self.connected:
            raise Exception("Database not connected")
        return []

_db_instance = DatabaseConnection()

def get_db() -> DatabaseConnection:
    \"\"\"Factory to get database connection.\"\"\"
    if not _db_instance.connected:
        _db_instance.connect()
    return _db_instance
""",
    "src/database/models.py": """\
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
    \"\"\"Get user by username.\"\"\"
    for u in db.data.get("users", []):
        if u.username == username:
            return u
    return None

def create_user(db, username: str, email: str, password_hash: str):
    \"\"\"Create a new user.\"\"\"
    user = User(generate_id(), username, email, password_hash)
    db.data.setdefault("users", []).append(user)
    return user

def get_user_by_id(db, user_id: str):
    \"\"\"Get user by ID.\"\"\"
    for u in db.data.get("users", []):
        if u.id == user_id:
            return u
    return None
""",
    "src/services/user_service.py": """\
from src.database.connection import get_db
from src.database.models import get_user_by_id

class UserService:
    def __init__(self):
        self.db = get_db()

    def get_profile(self, user_id: str):
        \"\"\"Get user profile.\"\"\"
        user = get_user_by_id(self.db, user_id)
        if not user:
            raise ValueError("User not found")
        return {"id": user.id, "username": user.username, "email": user.email}

    def update_profile(self, user_id: str, data: dict):
        \"\"\"Update user profile.\"\"\"
        user = get_user_by_id(self.db, user_id)
        if not user:
            raise ValueError("User not found")
        if "email" in data:
            user.email = data["email"]
        return True

    def list_users(self):
        \"\"\"List all users.\"\"\"
        return [{"id": u.id, "username": u.username} for u in self.db.data.get("users", [])]
""",
    "src/services/product_service.py": """\
from src.database.connection import get_db
from src.database.models import Product
from src.utils.helpers import generate_id

class ProductService:
    def __init__(self):
        self.db = get_db()

    def create_product(self, name: str, description: str, price: float, user_id: str):
        \"\"\"Create a product.\"\"\"
        product = Product(generate_id(), name, description, price, user_id)
        self.db.data.setdefault("products", []).append(product)
        return product

    def get_product(self, product_id: str):
        \"\"\"Get product by ID.\"\"\"
        for p in self.db.data.get("products", []):
            if p.id == product_id:
                return p
        return None

    def list_products(self):
        \"\"\"List all products.\"\"\"
        return self.db.data.get("products", [])

    def calculate_total(self, product_ids: list):
        \"\"\"Calculate total price of products.\"\"\"
        total = 0.0
        for pid in product_ids:
            p = self.get_product(pid)
            if p:
                total += p.price
        return total
""",
    "src/api/validators.py": """\
import re

def validate_email(email: str) -> bool:
    \"\"\"Validate email format.\"\"\"
    return bool(re.match(r"^[^@]+@[^@]+\.[^@]+$", email))

def validate_password(password: str) -> bool:
    \"\"\"Validate password strength.\"\"\"
    return len(password) >= 8

def validate_product_data(data: dict) -> tuple:
    \"\"\"Validate product data.\"\"\"
    if "name" not in data or not data["name"]:
        return False, "Name is required"
    if "price" not in data or data["price"] <= 0:
        return False, "Price must be positive"
    return True, ""

def sanitize_input(text: str) -> str:
    \"\"\"Sanitize input string.\"\"\"
    return text.strip().replace("<", "&lt;").replace(">", "&gt;")
""",
    "src/api/routes.py": """\
from src.auth.service import login_user, register_user
from src.auth.middleware import auth_required
from src.services.user_service import UserService
from src.services.product_service import ProductService
from src.api.validators import validate_email, validate_password, validate_product_data
from src.utils.helpers import format_response

def handle_login(request):
    \"\"\"Handle login route.\"\"\"
    data = request.get("body", {})
    try:
        result = login_user(data.get("username"), data.get("password"))
        return format_response(result, 200, "Login successful")
    except Exception as e:
        return format_response(None, 400, str(e))

def handle_register(request):
    \"\"\"Handle register route.\"\"\"
    data = request.get("body", {})
    if not validate_email(data.get("email", "")):
        return format_response(None, 400, "Invalid email")
    if not validate_password(data.get("password", "")):
        return format_response(None, 400, "Password too weak")
    try:
        result = register_user(data["username"], data["email"], data["password"])
        return format_response(result, 201, "Registered successfully")
    except Exception as e:
        return format_response(None, 400, str(e))

@auth_required
def handle_get_profile(request):
    \"\"\"Handle get profile route.\"\"\"
    user_service = UserService()
    user_id = request["user"]["user_id"]
    try:
        profile = user_service.get_profile(user_id)
        return format_response(profile, 200, "Profile retrieved")
    except Exception as e:
        return format_response(None, 404, str(e))

def handle_list_products(request):
    \"\"\"Handle list products route.\"\"\"
    product_service = ProductService()
    products = product_service.list_products()
    data = [{"id": p.id, "name": p.name, "price": p.price} for p in products]
    return format_response(data, 200, "Products retrieved")

@auth_required
def handle_create_product(request):
    \"\"\"Handle create product route.\"\"\"
    data = request.get("body", {})
    is_valid, msg = validate_product_data(data)
    if not is_valid:
        return format_response(None, 400, msg)
    
    product_service = ProductService()
    user_id = request["user"]["user_id"]
    product = product_service.create_product(data["name"], data.get("description", ""), data["price"], user_id)
    return format_response({"id": product.id}, 201, "Product created")
""",
    "src/utils/helpers.py": """\
import uuid
from datetime import datetime

def format_response(data, status: int, message: str) -> dict:
    \"\"\"Format standard API response.\"\"\"
    return {
        "status": status,
        "message": message,
        "data": data
    }

def calculate_total(prices: list) -> float:
    \"\"\"Calculate sum of prices.\"\"\"
    return sum(prices)

def generate_id() -> str:
    \"\"\"Generate a unique ID.\"\"\"
    return str(uuid.uuid4())

def format_datetime(dt: datetime) -> str:
    \"\"\"Format datetime to ISO string.\"\"\"
    return dt.isoformat()
""",
    "src/utils/logger.py": """\
import logging

def setup_logger(name: str) -> logging.Logger:
    \"\"\"Setup and return a logger.\"\"\"
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        logger.addHandler(ch)
    return logger

def log_request(method: str, path: str, status: int):
    \"\"\"Log an HTTP request.\"\"\"
    logger = setup_logger("request_logger")
    logger.info(f"{method} {path} - {status}")
""",
    "src/app.py": """\
from src.api.routes import handle_login, handle_register, handle_get_profile, handle_list_products, handle_create_product
from src.database.connection import get_db
from src.utils.logger import setup_logger

logger = setup_logger("app")

class Application:
    def __init__(self):
        self.routes = {}
        self.db = get_db()

    def setup(self):
        \"\"\"Setup the application.\"\"\"
        logger.info("Setting up application...")
        self.register_routes()
        self.db.connect()

    def register_routes(self):
        \"\"\"Register API routes.\"\"\"
        self.routes = {
            "POST /login": handle_login,
            "POST /register": handle_register,
            "GET /profile": handle_get_profile,
            "GET /products": handle_list_products,
            "POST /products": handle_create_product
        }
        logger.info(f"Registered {len(self.routes)} routes")

    def start(self):
        \"\"\"Start the application.\"\"\"
        logger.info("Application started")
        return True

def create_app() -> Application:
    \"\"\"Create an application instance.\"\"\"
    app = Application()
    app.setup()
    return app

if __name__ == "__main__":
    app = create_app()
    app.start()
""",
    "js/auth.js": """\
class AuthManager {
    constructor(apiClient) {
        this.apiClient = apiClient;
        this.tokenKey = 'auth_token';
    }
    
    async login(username, password) {
        const response = await this.apiClient.post('/login', { username, password });
        if (response.status === 200 && response.data.token) {
            localStorage.setItem(this.tokenKey, response.data.token);
            return true;
        }
        return false;
    }
    
    logout() {
        localStorage.removeItem(this.tokenKey);
    }
    
    getToken() {
        return localStorage.getItem(this.tokenKey);
    }
    
    isAuthenticated() {
        return !!this.getToken();
    }
}

export { AuthManager };
""",
    "js/api.js": """\
import { AuthManager } from './auth.js';

class ApiClient {
    constructor(baseUrl) {
        this.baseUrl = baseUrl;
    }

    async _request(endpoint, method, data = null) {
        const headers = { 'Content-Type': 'application/json' };
        const token = localStorage.getItem('auth_token');
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = { method, headers };
        if (data) {
            config.body = JSON.stringify(data);
        }

        const response = await fetch(`${this.baseUrl}${endpoint}`, config);
        return await response.json();
    }

    get(endpoint) { return this._request(endpoint, 'GET'); }
    post(endpoint, data) { return this._request(endpoint, 'POST', data); }
    put(endpoint, data) { return this._request(endpoint, 'PUT', data); }
    delete(endpoint) { return this._request(endpoint, 'DELETE'); }
}

function createApiClient(baseUrl) {
    return new ApiClient(baseUrl);
}

export { ApiClient, createApiClient };
""",
    "js/utils.js": """\
function formatDate(date) {
    if (!(date instanceof Date)) date = new Date(date);
    return date.toISOString().split('T')[0];
}

function debounce(fn, delay) {
    let timeoutId;
    return function (...args) {
        clearTimeout(timeoutId);
        timeoutId = setTimeout(() => fn.apply(this, args), delay);
    };
}

function formatCurrency(amount) {
    return `$${Number(amount).toFixed(2)}`;
}

class EventEmitter {
    constructor() {
        this.events = {};
    }
    on(event, listener) {
        if (!this.events[event]) this.events[event] = [];
        this.events[event].push(listener);
    }
    emit(event, ...args) {
        if (this.events[event]) {
            this.events[event].forEach(listener => listener(...args));
        }
    }
    off(event, listenerToRemove) {
        if (this.events[event]) {
            this.events[event] = this.events[event].filter(l => l !== listenerToRemove);
        }
    }
}

export { formatDate, debounce, formatCurrency, EventEmitter };
""",
    "ts/types.ts": """\
export interface User {
    id: string;
    username: string;
    email: string;
    createdAt: Date;
}

export interface Product {
    id: string;
    name: string;
    description: string;
    price: number;
    createdBy: string;
}

export interface ApiResponse<T> {
    data: T | null;
    status: number;
    message: string;
}

export interface AuthToken {
    token: string;
    expiresAt: number;
    userId: string;
}

export type RequestMethod = 'GET' | 'POST' | 'PUT' | 'DELETE';

export interface ClientConfig {
    baseUrl: string;
    timeout?: number;
}
""",
    "ts/client.ts": """\
import { User, Product, ApiResponse, RequestMethod, ClientConfig } from './types';

export class TypedApiClient {
    private baseUrl: string;

    constructor(config: ClientConfig) {
        this.baseUrl = config.baseUrl;
    }

    private async request<T>(method: RequestMethod, endpoint: string, data?: any): Promise<ApiResponse<T>> {
        // Mock fetch for demonstration
        return {
            status: 200,
            message: "Success",
            data: null
        };
    }

    async getUserProfile(): Promise<ApiResponse<User>> {
        return this.request<User>('GET', '/profile');
    }

    async listProducts(): Promise<ApiResponse<Product[]>> {
        return this.request<Product[]>('GET', '/products');
    }
}

export function createClient(config: ClientConfig): TypedApiClient {
    return new TypedApiClient(config);
}
""",
    "ts/validator.ts": """\
import { User, Product } from './types';

export interface ValidationResult {
    isValid: boolean;
    error?: string;
}

export function validateEmail(email: string): boolean {
    const re = /^[^@]+@[^@]+\.[^@]+$/;
    return re.test(email);
}

export function validatePassword(password: string): ValidationResult {
    if (password.length < 8) {
        return { isValid: false, error: "Password must be at least 8 characters" };
    }
    return { isValid: true };
}

export class InputValidator {
    validate(data: any): ValidationResult {
        if (!data) return { isValid: false, error: "Data is empty" };
        return { isValid: true };
    }

    sanitize(input: string): string {
        return input.replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }
}
"""
}

for path, content in files.items():
    full_path = os.path.join(base_dir, os.path.normpath(path))
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)

print(f"Created {len(files)} files successfully.")
