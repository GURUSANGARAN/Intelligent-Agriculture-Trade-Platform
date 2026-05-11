from flask import Flask, request, jsonify
from farmer import farmer_bp
import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split

app = Flask(__name__)

# ---------------- Register your existing blueprint ----------------
app.register_blueprint(farmer_bp, url_prefix="/api/farmer")

# ---------------- Load CSV & train AI model ----------------
CSV_FILE = "uploads/9ef84268-d588-465a-a308-a864a43d0070.csv"  # Your CSV file

data = pd.read_csv(CSV_FILE)
data = data.dropna(subset=['State', 'Market', 'Commodity', 'Variety', 'Grade', 'Min', 'Max', 'Modal_Price'])

# Encode categorical variables
le_state = LabelEncoder()
data['State_enc'] = le_state.fit_transform(data['State'])

le_market = LabelEncoder()
data['Market_enc'] = le_market.fit_transform(data['Market'])

le_commodity = LabelEncoder()
data['Commodity_enc'] = le_commodity.fit_transform(data['Commodity'])

le_variety = LabelEncoder()
data['Variety_enc'] = le_variety.fit_transform(data['Variety'])

le_grade = LabelEncoder()
data['Grade_enc'] = le_grade.fit_transform(data['Grade'])

# Feature from Min & Max
data['Min_Max_Avg'] = (data['Min'] + data['Max']) / 2

# Train RandomForest model
X = data[['State_enc', 'Market_enc', 'Commodity_enc', 'Variety_enc', 'Grade_enc', 'Min_Max_Avg']]
y = data['Modal_Price']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)
print(f"Model trained on {CSV_FILE}")

# ---------------- Flask route for AI price prediction ----------------
@app.route("/api/farmer/predict_price", methods=["POST"])
def predict_price():
    try:
        input_data = request.json
        # Transform input
        new_input = pd.DataFrame({
            'State_enc': [le_state.transform([input_data['State']])[0]],
            'Market_enc': [le_market.transform([input_data['Market']])[0]],
            'Commodity_enc': [le_commodity.transform([input_data['Commodity']])[0]],
            'Variety_enc': [le_variety.transform([input_data['Variety']])[0]],
            'Grade_enc': [le_grade.transform([input_data['Grade']])[0]],
            'Min_Max_Avg': [(input_data['Min'] + input_data['Max'])/2]
        })
        predicted_price = model.predict(new_input)[0]
        return jsonify({"Predicted_Modal_Price": round(predicted_price, 2)})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

# ---------------- Run Flask app ----------------
if __name__ == "__main__":
    app.run(debug=True)
