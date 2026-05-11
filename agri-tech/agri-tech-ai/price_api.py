from flask import Flask, jsonify
from flask_cors import CORS
import random

app = Flask(__name__)
CORS(app)

# Price Prediction API
@app.route("/api/price-prediction")
def price_prediction():
    crops = [
        {"id": 1, "crop": "Rice", "basePrice": 2600},
        {"id": 2, "crop": "Wheat", "basePrice": 2200},
        {"id": 3, "crop": "Maize", "basePrice": 1800},
    ]
    
    data = []
    for c in crops:
        change_percent = round(random.uniform(-5, 5), 1)
        current_price = c["basePrice"]
        predicted_price = round(current_price * (1 + change_percent / 100))
        confidence = random.randint(60, 95)
        risk_level = "High" if change_percent > 3 else "Medium" if change_percent > 1 else "Low"
        
        data.append({
            "id": c["id"],
            "crop": c["crop"],
            "currentPrice": current_price,
            "predictedPrice": predicted_price,
            "change": change_percent,
            "confidence": confidence,
            "riskLevel": risk_level,
            "trendDates": ["2025-12-16","2025-12-17","2025-12-18","2025-12-19"],
            "trendActual": [current_price, current_price+10, current_price-5, current_price+5],
            "trendPredicted": [predicted_price-30, predicted_price-15, predicted_price-5, predicted_price]
        })
    
    return jsonify(data)

# Pest Alerts API
@app.route("/api/pest-alerts")
def pest_alerts():
    pests = ["Locust", "Aphid", "Stem Borer", "Weevil"]
    crops = ["Rice", "Wheat", "Maize"]
    
    data = []
    for i in range(1, 6):  # generate 5 random alerts
        crop = random.choice(crops)
        pest = random.choice(pests)
        confidence = random.randint(60, 95)
        risk_level = "High" if confidence > 85 else "Medium" if confidence > 70 else "Low"
        trend_severity = [random.randint(20, confidence) for _ in range(4)]
        trend_dates = ["2025-12-16","2025-12-17","2025-12-18","2025-12-19"]
        
        data.append({
            "id": i,
            "crop": crop,
            "pest": pest,
            "confidence": confidence,
            "riskLevel": risk_level,
            "trendSeverity": trend_severity,
            "trendDates": trend_dates
        })
    
    return jsonify(data)

if __name__ == "__main__":
    app.run(debug=True)
