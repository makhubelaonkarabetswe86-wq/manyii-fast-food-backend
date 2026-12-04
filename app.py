
from flask import Flask, jsonify, request
from flask_cors import CORS
from database import create_tables, save_order

app = Flask(__name__)
CORS(app)

# Create database tables
create_tables()

# Temporary menu and prices
MENU = {
    "Classic Burger": 65,
    "Cheese Pizza": 85,
    "Crispy Chicken": 75
}


# Homepage
@app.route("/")
def home():
    return jsonify({
        "message": "Manyii's Fast Food API is running!",
        "status": "success"
    })


# Health check
@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "database": "connected"
    })


# Receive and save customer orders
@app.route("/orders", methods=["POST"])
def create_order():

    data = request.get_json()

    if not data:
        return jsonify({
            "error": "Missing order information"
        }), 400

    customer_name = data.get("customer_name")
    phone = data.get("phone")
    order_type = data.get("order_type")
    address = data.get("address")
    payment_method = data.get("payment_method")
    items = data.get("items")

    # Check required information
    if not all([
        customer_name,
        phone,
        order_type,
        payment_method,
        items
    ]):
        return jsonify({
            "error": "Complete all required fields"
        }), 400

    # Validate order type
    if order_type not in ["delivery", "collection"]:
        return jsonify({
            "error": "Invalid order type"
        }), 400

    # Validate payment method
    if payment_method not in ["online", "collection"]:
        return jsonify({
            "error": "Invalid payment method"
        }), 400

    # Delivery address check
    if order_type == "delivery" and not address:
        return jsonify({
            "error": "Delivery address required"
        }), 400

    # Check cart
    if not isinstance(items, list) or not items:
        return jsonify({
            "error": "Your cart is empty"
        }), 400

    order_items = []
    total = 0

    # Calculate prices using backend menu
    for item in items:

        if not isinstance(item, dict):
            return jsonify({
                "error": "Invalid cart item"
            }), 400

        name = item.get("name")
        quantity = item.get("quantity")

        if name not in MENU:
            return jsonify({
                "error": "Invalid food item"
            }), 400

        if type(quantity) is not int or quantity < 1 or quantity > 50:
            return jsonify({
                "error": "Invalid quantity"
            }), 400

        price = MENU[name]
        total += price * quantity

        order_items.append({
            "name": name,
            "quantity": quantity,
            "price": price
        })

    # Save order in database
    try:
        order_id = save_order(
            customer_name,
            phone,
            order_type,
            address,
            payment_method,
            total,
            order_items
        )

    except Exception:
        app.logger.exception("Could not save order")
        return jsonify({
            "error": "Could not save your order"
        }), 500

    # Return confirmation
    return jsonify({
        "message": "Order saved successfully!",
        "order_id": order_id,
        "total": total,
        "status": "Pending"
    }), 201


if __name__ == "__main__":
    app.run(debug=True)

