
import sqlite3

DATABASE = "manyii.db"

def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def create_tables():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            order_type TEXT NOT NULL,
            address TEXT,
            payment_method TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            food_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id)
        )
    """)

    connection.commit()
    connection.close()

def save_order(customer, phone, order_type, address,
               payment_method, total, items):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO orders (
            customer_name, phone, order_type,
            address, payment_method, total
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        customer, phone, order_type,
        address, payment_method, total
    ))

    order_id = cursor.lastrowid

    for item in items:
        cursor.execute("""
            INSERT INTO order_items (
                order_id, food_name, quantity, price
            )
            VALUES (?, ?, ?, ?)
        """, (
            order_id,
            item["name"],
            item["quantity"],
            item["price"]
        ))

    connection.commit()
    connection.close()

    return order_id

