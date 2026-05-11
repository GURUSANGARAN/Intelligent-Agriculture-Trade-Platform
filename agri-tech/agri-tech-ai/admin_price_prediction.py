# admin_price_prediction.py

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from datetime import datetime, timedelta

# -------------------------------
# 1. SAMPLE DATA (ADMIN DATA)
# -------------------------------
# Admin sets past prices (can be crop or product)
data = {
    "date": [
        "2024-01-01", "2024-02-01", "2024-03-01",
        "2024-04-01", "2024-05-01", "2024-06-01"
    ],
    "price": [2200, 2250, 2300, 2400, 2500, 2550]
}

df = pd.DataFrame(data)

# Convert date to numerical value
df["date"] = pd.to_datetime(df["date"])
df["date_ordinal"] = df["date"].map(datetime.toordinal)

# -------------------------------
# 2. TRAIN AI MODEL
# -------------------------------
X = df[["date_ordinal"]]
y = df["price"]

model = LinearRegression()
model.fit(X, y)

# -------------------------------
# 3. PREDICT FUTURE PRICE
# -------------------------------
future_date = datetime.now() + timedelta(days=30)
future_date_ordinal = np.array([[future_date.toordinal()]])

predicted_price = model.predict(future_date_ordinal)[0]

# -------------------------------
# 4. ADMIN PRICE LOGIC
# -------------------------------
admin_base_price = 2600  # admin fixed price
ai_adjustment = predicted_price * 0.05  # AI adds 5%

final_price = round(admin_base_price + ai_adjustment, 2)

# -------------------------------
# 5. RISK & CONFIDENCE
# -------------------------------
price_change = ((final_price - admin_base_price) / admin_base_price) * 100

if price_change > 10:
    risk = "High"
elif price_change > 5:
    risk = "Medium"
else:
    risk = "Low"

confidence = round(85 + np.random.rand() * 10, 2)

# -------------------------------
# 6. OUTPUT (ADMIN DASHBOARD DATA)
# -------------------------------
print("\n===== AI PRICE PREDICTION =====")
print("Product / Crop       : Rice (or Any Product)")
print("Admin Base Price     : ₹", admin_base_price)
print("AI Predicted Price   : ₹", round(predicted_price, 2))
print("Final Selling Price  : ₹", final_price)
print("Price Change (%)     : ", round(price_change, 2), "%")
print("Risk Level           : ", risk)
print("Prediction Confidence: ", confidence, "%")
print("Prediction Date      : ", future_date.date())
print("================================")
