
import logging
import os
import re

from flask import Flask, jsonify, request
from flask_cors import CORS
from database import create_tables, save_order

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
logging.basicConfig(level=logging.INFO)

# Configure FRONTEND_ORIGIN in Render before public launch.
frontend_origin = os.environ.get("FRONTEND_ORIGIN")

if frontend_origin:
    CORS(app, resources={
        r"/*": {"origins": [frontend_origin]}
    })
else:
    CORS(app)

create_tables()


# OFFICIAL MANYIIE'S FAST FOOD MENU
# These server-side prices are authoritative.

MENU = {
    "dikuku-bester": {
        "name": "Dikuku Bester",
        "price": 21
    },
    "sizwe-nineteen": {
        "name": "Sizwe Nineteen",
        "price": 26
    },
    "tazer-bouy": {
        "name": "Tazer Bouy",
        "price": 28
    },
    "tsekeleke": {
        "name": "Tsekeleke",
        "price": 30
    },
    "dedrick": {
        "name": "Dedrick",
        "price": 32
    },
    "kopano-the-future": {
        "name": "Kopano the Future",
        "price": 34
    },
    "black-cat-girl": {
        "name": "Black Cat Girl",
        "price": 37
    },
    "sosh-vlogs": {
        "name": "Sosh Vlogs",
        "price": 40
    },
    "andile-ngidi": {
        "name": "Andile Ngidi",
        "price": 45
    },
    "manyiie-the-president": {
        "name": "Manyiie the President",
        "price": 55
    },

    # OTHER MEALS

    "steak-wors-chips-salad": {
        "name": "Steak, Wors, Chips & Salad",
        "price": 65
    },
    "steak-chips-salad": {
        "name": "Steak, Chips & Salad",
        "price": 55
    },
    "three-wings-chips-salad": {
        "name": "3 Wings, Chips & Salad",
        "price": 45
    },

    # CHIPS

    "small-chips": {
        "name": "Small Chips",
        "price": 20
    },
    "medium-chips": {
        "name": "Medium Chips",
        "price": 30
    },
    "large-chips": {
        "name": "Large Chips",
        "price": 50
    }
}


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


@app.route("/orders", methods=["POST"])
def create_order():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Please send valid order information."
        }), 400

    customer_name = str(
        data.get("customer_name", "")
    ).strip()

    phone = str(data.get("phone", "")).strip()

    order_type = data.get("order_type")

    address = str(
        data.get("address", "")
    ).strip()

    payment_method = data.get("payment_method")

    items = data.get("items")

    # CUSTOMER VALIDATION

    if not customer_name or len(customer_name) > 80:
        return jsonify({
            "error": "Enter your name (maximum 80 characters)."
        }), 400

    if (
        not phone
        or len(phone) > 20
        or not re.fullmatch(r"[0-9+\-()\s]{7,20}", phone)
    ):
        return jsonify({
            "error": "Enter a valid phone number."
        }), 400

    # ORDER METHOD VALIDATION

    if order_type not in ["delivery", "collection"]:
        return jsonify({
            "error": "Choose delivery or collection."
        }), 400

    if order_type == "delivery":
        if not address or len(address) > 300:
            return jsonify({
                "error": "Enter your delivery address."
            }), 400

    # PAYMENT VALIDATION
    # Online payments are not integrated yet.

    if payment_method != "cash":
        return jsonify({
            "error": "Online payments are not available yet. Please choose cash payment."
        }), 400

    # CART VALIDATION

    if (
        not isinstance(items, list)
        or not items
        or len(items) > 30
    ):
        return jsonify({
            "error": "Your cart is empty or contains too many items."
        }), 400

    order_items = []
    total = 0

    # CALCULATE PRICES ON THE SERVER

    for item in items:

        if not isinstance(item, dict):
            return jsonify({
                "error": "Invalid cart item."
            }), 400

        item_id = item.get("id")
        quantity = item.get("quantity")

        if item_id not in MENU:
            return jsonify({
                "error": "Invalid menu item. Please refresh the website."
            }), 400

        if (
            type(quantity) is not int
            or quantity < 1
            or quantity > 50
        ):
            return jsonify({
                "error": "Quantity must be between 1 and 50."
            }), 400

        menu_item = MENU[item_id]

        price = menu_item["price"]

        total += price * quantity

        order_items.append({
            "name": menu_item["name"],
            "quantity": quantity,
            "price": price
        })

    # SAVE ORDER TO DATABASE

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
            "error": "The restaurant could not save your order."
        }), 500

    return jsonify({
        "message": "Order saved successfully!",
        "order_id": order_id,
        "total": total,
        "status": "Pending"
    }), 201


if __name__ == "__main__":
    app.run(debug=True)


