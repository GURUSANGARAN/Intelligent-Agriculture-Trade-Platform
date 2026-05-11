from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route("/")
def home():
    return "Flask is running!"

# Market filters API
@app.route("/api/market-filters")
def get_market_filters():
    data = [
        {"id": 1, "market": "Delhi", "state": "Delhi"},
        {"id": 2, "market": "Mumbai", "state": "Maharashtra"},
        {"id": 3, "market": "Kolkata", "state": "West Bengal"},
    ]
    return jsonify(data)

# Crop prices API
@app.route("/api/price-prediction")
def get_price_prediction():
    data = [
        {"id": 1, "crop": "Rice", "currentPrice": 2600},
        {"id": 2, "crop": "Wheat", "currentPrice": 2200},
        {"id": 3, "crop": "Maize", "currentPrice": 1800},
    ]
    return jsonify(data)

# Add more endpoints here if needed
# e.g., /api/market-list, /api/state-list, etc.

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)
