
import os
import psycopg2
from psycopg2.extras import RealDictCursor

DATABASE_URL = os.environ.get("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is missing")


def get_connection():
    return psycopg2.connect(
        DATABASE_URL,
        sslmode="require"
    )


def create_tables():
    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS orders (
                        id SERIAL PRIMARY KEY,
                        customer_name TEXT NOT NULL,
                        phone TEXT NOT NULL,
                        order_type TEXT NOT NULL,
                        address TEXT,
                        payment_method TEXT NOT NULL,
                        total DOUBLE PRECISION NOT NULL,
                        status TEXT DEFAULT 'Pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS order_items (
                        id SERIAL PRIMARY KEY,
                        order_id INTEGER NOT NULL,
                        food_name TEXT NOT NULL,
                        quantity INTEGER NOT NULL,
                        price DOUBLE PRECISION NOT NULL,
                        FOREIGN KEY (order_id)
                            REFERENCES orders(id)
                    )
                """)
    finally:
        connection.close()


def save_order(customer, phone, order_type, address,
               payment_method, total, items):

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO orders (
                        customer_name, phone, order_type,
                        address, payment_method, total
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    customer, phone, order_type,
                    address, payment_method, total
                ))

                order_id = cursor.fetchone()[0]

                for item in items:
                    cursor.execute("""
                        INSERT INTO order_items (
                            order_id, food_name, quantity, price
                        )
                        VALUES (%s, %s, %s, %s)
                    """, (
                        order_id,
                        item["name"],
                        item["quantity"],
                        item["price"]
                    ))

        return order_id

    finally:
        connection.close()


# GET ALL ORDERS

def get_orders():
    connection = get_connection()

    try:
        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute("""
                SELECT *
                FROM orders
                ORDER BY created_at DESC
            """)

            orders = [dict(order) for order in cursor.fetchall()]

            for order in orders:
                cursor.execute("""
                    SELECT food_name, quantity, price
                    FROM order_items
                    WHERE order_id = %s
                """, (order["id"],))

                order["items"] = [
                    dict(item) for item in cursor.fetchall()
                ]

                order["created_at"] = (
                    order["created_at"].isoformat()
                    if order["created_at"] else None
                )

            return orders

    finally:
        connection.close()


# UPDATE ORDER STATUS

def update_order_status(order_id, status):
    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE orders
                    SET status = %s
                    WHERE id = %s
                """, (status, order_id))

                return cursor.rowcount > 0

    finally:
        connection.close()


# SALES SUMMARY

def get_sales_summary():
    connection = get_connection()

    try:
        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute("""
                SELECT
                    COUNT(*) AS total_orders,
                    COALESCE(SUM(total), 0) AS total_sales,
                    COUNT(*) FILTER (
                        WHERE created_at::date = CURRENT_DATE
                    ) AS orders_today,
                    COALESCE(SUM(total) FILTER (
                        WHERE created_at::date = CURRENT_DATE
                    ), 0) AS sales_today
                FROM orders
            """)

            return dict(cursor.fetchone())

    finally:
        connection.close()


