import pandas as pd
from sklearn.linear_model import LinearRegression
import joblib
from datetime import datetime

data = {
    "date": [
        "2024-01-01", "2024-02-01", "2024-03-01",
        "2024-04-01", "2024-05-01", "2024-06-01"
    ],
    "price": [2200, 2300, 2350, 2450, 2550, 2600]
}

df = pd.DataFrame(data)
df["date"] = pd.to_datetime(df["date"])
df["date_ordinal"] = df["date"].map(datetime.toordinal)

X = df[["date_ordinal"]]
y = df["price"]

model = LinearRegression()
model.fit(X, y)

joblib.dump(model, "price_model.pkl")

print("✅ AI Model Trained & Saved")
