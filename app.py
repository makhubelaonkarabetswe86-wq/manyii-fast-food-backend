
from flask import Flask, jsonify
from flask_cors import CORS
from database import create_tables

app = Flask(__name__)
CORS(app)

create_tables()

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

if __name__ == "__main__":
    app.run(debug=True)
