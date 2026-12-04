
from flask import Flask, jsonify, request
from flask_cors import CORS
from database import create_tables, get_connection, save_order

app = Flask(__name__)
CORS(app)

create_tables()

MENU = {
    "Classic Burger": 65,
    "Cheese Pizza": 85,
    "Crispy Chicken": 75
}

@app.route("/")
def home():
    return jsonify({
        "message": "Manyii's Fast Food API is running!",
        "status": "success"
    })

@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "database": "connected"
    })

@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Missing order information"}), 400

    customer_name = data.get("customer_name")
    phone = data.get("phone")
    order_type = data.get("order_type")
    address = data.get("address")
    payment_method = data.get("payment_method")
    items = data.get("items")

    if not all([customer_name, phone, order_type, payment_method, items]):
        return jsonify({"error": "Please complete all required fields"}), 400

    if order_type not in ["delivery", "collection"]:
        return jsonify({"error": "Invalid order type"}), 400

    if payment_method not in ["online", "collection"]:
        return jsonify({"error": "Invalid payment method"}), 400

    if order_type == "delivery" and not address:
        return jsonify({"error": "Delivery address is required"}), 400

    return jsonify({
        "message": "Order information received successfully!",
        "status": "received"
    }), 201


if __name__ == "__main__":
    app.run(debug=True)
