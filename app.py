
import logging
import os
import re
from functools import wraps
from datetime import datetime, timedelta, timezone

import jwt
from flask import Flask, jsonify, request, g
from flask_cors import CORS

from database import (
    create_tables,
    save_order,
    get_orders,
    update_order_status,
    get_sales_summary
)

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

logging.basicConfig(level=logging.INFO)

frontend_origin = os.environ.get("FRONTEND_ORIGIN")

if frontend_origin:
    CORS(app, resources={
        r"/*": {"origins": [frontend_origin]}
    })
else:
    CORS(app)

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
ADMIN_SECRET_KEY = os.environ.get("ADMIN_SECRET_KEY")

if not all([
    ADMIN_USERNAME,
    ADMIN_PASSWORD,
    ADMIN_SECRET_KEY
]):
    raise RuntimeError("Admin environment variables are missing")

create_tables()


# OFFICIAL MENU

MENU = {
    "dikuku-bester": {"name": "Dikuku Bester", "price": 21},
    "sizwe-nineteen": {"name": "Sizwe Nineteen", "price": 26},
    "tazer-bouy": {"name": "Tazer Bouy", "price": 28},
    "tsekeleke": {"name": "Tsekeleke", "price": 30},
    "dedrick": {"name": "Dedrick", "price": 32},
    "kopano-the-future": {"name": "Kopano the Future", "price": 34},
    "black-cat-girl": {"name": "Black Cat Girl", "price": 37},
    "sosh-vlogs": {"name": "Sosh Vlogs", "price": 40},
    "andile-ngidi": {"name": "Andile Ngidi", "price": 45},
    "manyiie-the-president": {"name": "Manyiie the President", "price": 55},

    "steak-wors-chips-salad": {
        "name": "Steak, Wors, Chips & Salad", "price": 65
    },
    "steak-chips-salad": {
        "name": "Steak, Chips & Salad", "price": 55
    },
    "three-wings-chips-salad": {
        "name": "3 Wings, Chips & Salad", "price": 45
    },

    "small-chips": {"name": "Small Chips", "price": 20},
    "medium-chips": {"name": "Medium Chips", "price": 30},
    "large-chips": {"name": "Large Chips", "price": 50}
}


# ADMIN AUTHENTICATION

def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Admin login required"}), 401

        token = auth_header.split(" ", 1)[1].strip()

        try:
            payload = jwt.decode(
                token,
                ADMIN_SECRET_KEY,
                algorithms=["HS256"]
            )

            if payload.get("username") != ADMIN_USERNAME:
                return jsonify({"error": "Invalid token"}), 401

            g.admin = payload["username"]

        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Login expired. Please log in again."}), 401

        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid login token"}), 401

        return function(*args, **kwargs)

    return wrapper


@app.route("/")
def home():
    return jsonify({
        "message": "Manyiie's Fast Food API is running!",
        "status": "success"
    })


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "database": "connected"
    })


# CUSTOMER ORDERING

@app.route("/orders", methods=["POST"])
def create_order():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Please send valid order information."}), 400

    customer_name = str(data.get("customer_name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    order_type = data.get("order_type")
    address = str(data.get("address", "")).strip()
    payment_method = data.get("payment_method")
    items = data.get("items")

    if not customer_name or len(customer_name) > 80:
        return jsonify({"error": "Enter your name (maximum 80 characters)."}), 400

    if (
        not phone
        or len(phone) > 20
        or not re.fullmatch(r"[0-9+\-()\s]{7,20}", phone)
    ):
        return jsonify({"error": "Enter a valid phone number."}), 400

    if order_type not in ["delivery", "collection"]:
        return jsonify({"error": "Choose delivery or collection."}), 400

    if order_type == "delivery":
        if not address or len(address) > 300:
            return jsonify({"error": "Enter your delivery address."}), 400

    if payment_method != "cash":
        return jsonify({
            "error": "Online payments are not available yet. Please choose cash payment."
        }), 400

    if not isinstance(items, list) or not items or len(items) > 30:
        return jsonify({"error": "Your cart is empty or contains too many items."}), 400

    order_items = []
    total = 0

    for item in items:

        if not isinstance(item, dict):
            return jsonify({"error": "Invalid cart item."}), 400

        item_id = item.get("id")
        quantity = item.get("quantity")

        if item_id not in MENU:
            return jsonify({"error": "Invalid menu item. Please refresh the website."}), 400

        if type(quantity) is not int or quantity < 1 or quantity > 50:
            return jsonify({"error": "Quantity must be between 1 and 50."}), 400

        menu_item = MENU[item_id]
        price = menu_item["price"]

        total += price * quantity

        order_items.append({
            "name": menu_item["name"],
            "quantity": quantity,
            "price": price
        })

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
        return jsonify({"error": "The restaurant could not save your order."}), 500

    return jsonify({
        "message": "Order saved successfully!",
        "order_id": order_id,
        "total": total,
        "status": "Pending"
    }), 201


# ADMIN LOGIN

@app.route("/admin/login", methods=["POST"])
def admin_login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid login information"}), 400

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({"error": "Invalid username or password"}), 401

    if (
        not __import__("hmac").compare_digest(username, ADMIN_USERNAME)
        or not __import__("hmac").compare_digest(password, ADMIN_PASSWORD)
    ):
        return jsonify({"error": "Incorrect username or password"}), 401

    token = jwt.encode({
        "username": ADMIN_USERNAME,
        "exp": datetime.now(timezone.utc) + timedelta(hours=2)
    }, ADMIN_SECRET_KEY, algorithm="HS256")

    return jsonify({
        "message": "Login successful",
        "token": token
    })


# VIEW ALL ORDERS

@app.route("/admin/orders", methods=["GET"])
@admin_required
def admin_orders():

    try:
        return jsonify({
            "orders": get_orders()
        })

    except Exception:
        app.logger.exception("Could not retrieve orders")
        return jsonify({"error": "Could not retrieve orders"}), 500


# UPDATE ORDER STATUS

@app.route("/admin/orders/<int:order_id>/status", methods=["PATCH"])
@admin_required
def admin_update_status(order_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request"}), 400

    status = data.get("status")

    allowed_statuses = [
        "Pending",
        "Preparing",
        "Ready",
        "Completed",
        "Cancelled"
    ]

    if status not in allowed_statuses:
        return jsonify({"error": "Invalid order status"}), 400

    try:
        updated = update_order_status(order_id, status)

        if not updated:
            return jsonify({"error": "Order not found"}), 404

        return jsonify({
            "message": "Order status updated",
            "order_id": order_id,
            "status": status
        })

    except Exception:
        app.logger.exception("Could not update order")
        return jsonify({"error": "Could not update order"}), 500


# SALES SUMMARY

@app.route("/admin/sales", methods=["GET"])
@admin_required
def admin_sales():

    try:
        return jsonify(get_sales_summary())

    except Exception:
        app.logger.exception("Could not calculate sales")
        return jsonify({"error": "Could not calculate sales"}), 500


if __name__ == "__main__":
    app.run()
