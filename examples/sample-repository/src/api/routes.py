from src.auth.service import login_user, register_user
from src.auth.middleware import auth_required
from src.services.user_service import UserService
from src.services.product_service import ProductService
from src.api.validators import validate_email, validate_password, validate_product_data
from src.utils.helpers import format_response

def handle_login(request):
    """Handle login route."""
    data = request.get("body", {})
    try:
        result = login_user(data.get("username"), data.get("password"))
        return format_response(result, 200, "Login successful")
    except Exception as e:
        return format_response(None, 400, str(e))

def handle_register(request):
    """Handle register route."""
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
    """Handle get profile route."""
    user_service = UserService()
    user_id = request["user"]["user_id"]
    try:
        profile = user_service.get_profile(user_id)
        return format_response(profile, 200, "Profile retrieved")
    except Exception as e:
        return format_response(None, 404, str(e))

def handle_list_products(request):
    """Handle list products route."""
    product_service = ProductService()
    products = product_service.list_products()
    data = [{"id": p.id, "name": p.name, "price": p.price} for p in products]
    return format_response(data, 200, "Products retrieved")

@auth_required
def handle_create_product(request):
    """Handle create product route."""
    data = request.get("body", {})
    is_valid, msg = validate_product_data(data)
    if not is_valid:
        return format_response(None, 400, msg)
    
    product_service = ProductService()
    user_id = request["user"]["user_id"]
    product = product_service.create_product(data["name"], data.get("description", ""), data["price"], user_id)
    return format_response({"id": product.id}, 201, "Product created")
