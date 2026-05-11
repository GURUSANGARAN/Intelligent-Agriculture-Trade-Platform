# =========================================================
# app.py – Agri AI Backend (Merged Manual Prices + MySQL)
# =========================================================

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import razorpay
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

app = Flask(__name__)
CORS(app)

razorpay_client = razorpay.Client(auth=("rzp_test_SfE3UtvvV58hXB", "flx0OKD1fmOqhG9O5euUQbEm"))
# =========================================================
# MYSQL CONFIG
# =========================================================
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "123",
    "database": "farmerdb"
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

# ===================== HELPER =====================
def get_farmer_id(phone):
    """
    Returns the farmer ID for a given phone number.
    Returns None if not found.
    """
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id FROM farmers WHERE phone = %s", (phone,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row["id"] if row else None
# =========================================================
# In-memory 6-Month Market Prices (Manual)
# =========================================================
market_price_history_manual = {
    # ================= VEGETABLES =================
    "tomato": [35,40,38,42,45,40],
    "onion": [25,28,30,32,35,30],
    "carrot": [20,22,25,24,26,23],
    "cabbage": [18,20,22,21,23,20],
    "pumpkin": [15,18,17,20,22,18],
    "capsicum": [40,42,45,43,48,44],
    "brinjal": [25,28,30,27,32,29],
    "ridgeguard (tori)": [30,32,35,33,38,34],
    "bitter gourd": [35,37,40,38,42,39],
    "bottle gourd": [20,22,25,23,26,24],
    "snake gourd": [22,25,27,24,28,25],
    "chow chow": [18,20,22,21,23,20],
    "knool khol": [15,18,17,19,20,17],
    "green beans": [40,42,45,43,48,44],
    "cluster beans": [25,28,30,27,32,29],
    "cowpea (veg)": [30,32,35,33,38,34],
    "french beans": [35,37,40,38,42,39],
    "spinach": [15,18,17,19,20,17],
    "leafy vegetables": [12,15,14,16,18,15],
    "amaranthus": [18,20,22,21,23,20],
    "green chilli": [50,55,53,57,60,55],
    "garlic": [60,62,65,63,68,64],
    "ginger (green)": [55,58,60,57,62,59],
    "thondekai": [20,22,25,23,26,24],
    "avare": [30,32,35,33,38,34],
    "peas wet": [35,37,40,38,42,39],
    "potato": [20,22,25,24,26,23],
    "sweet potato": [18,20,22,21,23,20],
    "tinda": [15,18,17,19,20,17],
    "raddish": [12,15,14,16,18,15],
    "sem": [20,22,25,23,26,24],
    "indian beans": [25,28,30,27,32,29],
    "yam (ratalu)": [35,37,40,38,42,39],
    "elephant yam (suran)": [40,42,45,43,48,44],
    "ashgourd": [18,20,22,21,23,20],
    "colacasia (taro)": [22,25,27,24,28,25],
    "pointed gourd (parval)": [25,28,30,27,32,29],
    "arhar (whole)": [50,52,55,53,58,54],
    "kaddu": [15,18,17,19,20,17],
    "marrow": [18,20,22,21,23,20],
    "tomato hybrids": [38,40,42,41,45,41],
    "local cucumber (kheera)": [12,15,14,16,18,15],
    "field pea": [30,32,35,33,38,34],
    "green peas": [35,37,40,38,42,39],
    "beetroot": [20,22,25,24,26,23],
    "turnip": [15,18,17,19,20,17],

    # ================= FRUITS =================
    "apple": [120,125,130,128,135,130],
    "guava": [60,65,63,68,70,66],
    "kinnow": [50,55,53,57,60,55],
    "pineapple": [45,48,50,47,52,49],
    "papaya": [35,38,36,40,42,38],
    "custard apple": [70,72,75,73,78,74],
    "mango (raw-ripe)": [90,95,92,98,100,96],
    "banana – green": [30,32,34,33,36,34],
    "banana – ripe": [35,38,36,40,42,38],
    "lemon": [40,42,45,43,48,44],
    "lime": [38,40,42,41,45,42],
    "jack fruit": [50,55,53,57,60,55],
    "sapota": [60,62,65,63,68,64],
    "pears": [80,85,83,88,90,85],
    "persimon": [100,105,102,108,110,105],
    "ber": [35,38,36,40,42,38],
    "seetaphal": [70,72,75,73,78,74],
    "mousambi": [45,48,50,47,52,49],
    "orange": [50,52,55,53,58,54],
    "grapes": [120,125,130,128,135,130],
    "karbuja (musk melon)": [60,65,63,68,70,66],
    "anjura (fig)": [100,105,102,108,110,105],
    "pomegranate": [80,85,83,88,90,85],
    "tender coconut": [40,42,45,43,48,44],
    "guava alahabad": [65,68,70,67,72,68],
    "poovan banana": [35,38,36,40,42,38],

    # Mango varieties
    "mango – alphonso": [200,210,205,215,220,210],
    "mango – kesar": [180,185,182,188,190,185],
    "mango – totapuri": [150,155,152,158,160,155],
    "mango – badami": [140,145,142,148,150,145],
    "mango – neelum": [130,135,132,138,140,135],
    "mango – langra": [120,125,122,128,130,125],
    "mango – raspuri": [160,165,162,168,170,165],
    "mango – banganapalli": [170,175,172,178,180,175],
    "mango – suvernarekha": [190,195,192,198,200,195],
    "mango – dussehri": [150,155,152,158,160,155],
    "mango – himsagar": [200,210,205,215,220,210],
    "mango – amrapali": [180,185,182,188,190,185],
    "mango – mallika": [160,165,162,168,170,165],
    "mango – rajapuri": [140,145,142,148,150,145],
    "mango – pairi": [130,135,132,138,140,135],
    "mango – organic": [180,185,182,188,190,185],

    "grapes – red": [120,125,130,128,135,130],
    "grapes – black": [130,135,140,138,145,140],

    # ================= GRAINS =================
    "rice (common)": [60,62,65,63,68,64],
    "basmati rice": [120,125,130,128,135,130],
    "samba masuri": [80,85,82,88,90,85],
    "super ponni": [75,78,80,77,82,79],
    "paddy (common)": [50,52,55,53,58,54],
    "paddy (organic)": [70,72,75,73,78,74],
    "jowar (white)": [40,42,45,43,48,44],
    "jowar (yellow)": [38,40,42,41,45,42],
    "bajra": [35,38,36,40,42,38],
    "maize / corn": [30,32,35,33,38,34],
    "maize / corn – organic": [45,48,50,47,52,49],
    "wheat": [50,52,55,53,58,54],
    "wheat – organic": [60,62,65,63,68,64],
    "barley (jau)": [35,38,36,40,42,38],
    "rch-2": [55,58,60,57,62,59]
}



# =========================================================
# Holt’s Linear Trend Algorithm
# =========================================================
def holt_linear_trend(prices, alpha=0.8, beta=0.2):
    if len(prices) < 2:
        return prices[-1] if prices else 0
    level = prices[0]
    trend = prices[1] - prices[0]
    for i in range(1, len(prices)):
        prev_level = level
        level = alpha * prices[i] + (1 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1 - beta) * trend
    return level + trend

# =========================================================
# ROOT
# =========================================================
@app.route("/")
def home():
    return "✅ Agri Backend Running (Manual Prices + MySQL)"

# =========================================================
# AI PRICE PREDICT
# =========================================================
@app.route("/api/farmer/predict_price", methods=["POST"])
def suggest_price():
    data = request.json
    product_name = data.get("product_name", "").lower().strip()
    crate_weight = float(data.get("crate_weight") or 1)
    if crate_weight not in [1,2,3]:
        crate_weight = 1

    # Farmer cost dummy
    dummy_costs = {"seed_cost":10,"fertilizer_cost":5,"labour_cost":8,"transport_cost":2}
    total_cost = sum(dummy_costs.values())
    cost_per_kg = total_cost / crate_weight

    # Market AI Prediction
    past_prices = market_price_history_manual.get(product_name, [])
    if past_prices:
        predicted_market_price = holt_linear_trend(past_prices)
    else:
        predicted_market_price = cost_per_kg

    # Add Profit Margin
    profit_margin = 0.20
    price_with_margin = cost_per_kg * (1 + profit_margin)

    # Seasonal Adjustment
    current_month = datetime.now().month
    seasonal_multiplier = 1.0
    if product_name == "tomato" and current_month in [12,1,2]:
        seasonal_multiplier = 1.1
    price_with_margin *= seasonal_multiplier

    # Final Price
    suggested_price_per_kg = max(price_with_margin, predicted_market_price)
    final_price_total = suggested_price_per_kg * crate_weight

    return jsonify({
        "product": product_name.title(),
        "crate_weight_kg": crate_weight,
        "predicted_price_per_kg": round(suggested_price_per_kg,2),
        "final_price_for_crate": round(final_price_total,2)
    })

### regression
# =========================================================
# Simple Linear Regression (for B2B)
# =========================================================
def linear_regression_predict(prices):
    n = len(prices)
    if n == 0:
        return 0
    if n == 1:
        return prices[0]

    x = list(range(1, n+1))  # time (1,2,3,...)
    y = prices

    x_mean = sum(x) / n
    y_mean = sum(y) / n

    num = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n))
    den = sum((x[i] - x_mean)**2 for i in range(n))

    slope = num / den if den != 0 else 0
    intercept = y_mean - slope * x_mean

    next_x = n + 1
    predicted_price = intercept + slope * next_x

    return predicted_price
# =========================================================
# B2B BULK PRICE PREDICTION (Regression)
# =========================================================

# =========================================================
# WHOLESALER BULK PRODUCTS
# =========================================================

##
# =========================================================
# TOGGLE BULK (Farmer Control)
# =========================================================
@app.route("/api/product/toggle-bulk/<int:product_id>", methods=["PUT"])
def toggle_bulk(product_id):
    data = request.json

    is_bulk = int(data.get("is_bulk", 0))
    bulk_price = float(data.get("bulk_price", 0))
    min_qty = int(data.get("min_bulk_quantity", 0))

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE products
        SET is_bulk=%s, bulk_price=%s, min_bulk_quantity=%s
        WHERE id=%s
    """, (is_bulk, bulk_price, min_qty, product_id))

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"success": True, "message": "Bulk updated"})
# =========================================================
# NOTIFICATIONS
# =========================================================
def add_notification(product_id, message, farmer_phone=""):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO notifications (product_id, message, farmer_phone)
        VALUES (%s, %s, %s)
    """, (product_id, message, farmer_phone))
    conn.commit()
    cur.close()
    conn.close()

# =========================================================
# PRODUCTS (with farmer info & numeric fix)
# =========================================================
@app.route("/api/marketplace-products")
def get_products():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT 
            p.id, p.name_en, p.name_ta, p.name_hi, p.category, p.price, p.stock, p.aiPrice,
            f.id AS farmer_id, f.name AS farmer_name, f.phone AS farmer_phone
        FROM products p
        LEFT JOIN farmers f ON p.farmer_id = f.id
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    for r in rows:
        r["name"] = {
            "en": r.pop("name_en") or "",
            "ta": r.pop("name_ta") or "",
            "hi": r.pop("name_hi") or ""
        }
        r["price"] = float(r["price"]) if r["price"] else 0
        r["aiPrice"] = float(r.get("aiPrice") or 0)
        r["stock"] = int(r["stock"] or 0)
        if r.get("farmer_name") and r.get("farmer_id"):
            r["farmer"] = r.pop("farmer_name")
        else:
            r["farmer"] = "Unknown"
            r["farmer_id"] = None
            add_notification(r["id"], "Farmer unknown for this product", farmer_phone=r.get("farmer_phone") or "")
    return jsonify(rows)

# =========================================================
# ADD PRODUCT
# =========================================================
@app.route("/api/add-product", methods=["POST"])
def add_product():
    d = request.json
    conn = get_db_connection()
    cur = conn.cursor()
    farmer_id = d.get("farmer_id", None)
    cur.execute("""
        INSERT INTO products
        (name_en, name_ta, name_hi, category, price, aiPrice, stock, farmer_id)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        d["name"]["en"], d["name"].get("ta",""), d["name"].get("hi",""),
        d["category"], float(d["price"]), float(d.get("aiPrice",0)), int(d["stock"]), farmer_id
    ))
    conn.commit()
    pid = cur.lastrowid
    cur.close()
    conn.close()
    return jsonify({"success": True, "product": {**d, "id": pid}})

# =========================================================
# DELETE PRODUCT
# =========================================================
@app.route("/api/delete-product/<int:id>", methods=["POST"])
def delete_product(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM products WHERE id=%s", (id,))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"success": True})

# =========================================================
# FARMER PROFILE
# =========================================================
@app.route("/api/farmer/profile/<phone>", methods=["PUT"])
def update_farmer_name(phone):
    data = request.get_json()
    name = data.get("name")

    if not name:
        return jsonify({"success": False, "message": "Name is required"}), 400

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    try:
        # Update name only
        cur.execute("UPDATE farmers SET name=%s WHERE phone=%s", (name, phone))
        conn.commit()

        # Fetch updated farmer
        cur.execute("SELECT id, name, phone FROM farmers WHERE phone=%s", (phone,))
        updated_farmer = cur.fetchone()
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cur.close()
        conn.close()

    return jsonify({"success": True, "data": updated_farmer})

# =========================================================
# CUSTOMER ORDERS
# =========================================================
@app.route("/api/customer/orders/<phone>", methods=["GET"])
def get_customer_orders(phone):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT o.id,o.product_id,o.quantity,o.total_price,o.order_status,o.created_at,
               p.name_en,p.name_ta,p.name_hi
        FROM orders o
        JOIN products p ON o.product_id = p.id
        WHERE o.customer_phone=%s
        ORDER BY o.created_at DESC
    """, (phone,))
    orders = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify({"success": True, "orders": orders})

@app.route("/api/place-order", methods=["POST"])
def place_order():
    data = request.json
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO orders (product_id, farmer_id, quantity, total_price, customer_phone)
        VALUES (%s,%s,%s,%s,%s)
    """, (data["product_id"], data["farmer_id"], data["quantity"], data["total_price"], data["customer_phone"]))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"success": True})

@app.route("/api/update-order-status/<int:order_id>", methods=["POST"])
def update_order_status(order_id):
    data = request.json
    status = data.get("status")
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE orders SET order_status=%s WHERE id=%s", (status, order_id))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"success": True})

# =========================================================
# FARMER DASHBOARD SUMMARY
# =========================================================

# =========================================================
# FARMER DASHBOARD SUMMARY
# =========================================================
@app.route("/api/farmer/summary/<phone>")
def farmer_summary(phone):
    try:
        farmer_id = get_farmer_id(phone)
        if not farmer_id:
            return jsonify({"success": False, "message": "Farmer not found"}), 404

        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        # Summary
        cur.execute("""
            SELECT COUNT(*) AS active_orders,
                   SUM(total_price) AS total_earnings
            FROM orders
            WHERE farmer_id = %s
        """, (farmer_id,))
        row = cur.fetchone()

        # Top products (fallback if none)
        cur.execute("""
            SELECT p.name_en, SUM(o.quantity) AS total_qty
            FROM orders o
            JOIN products p ON o.product_id = p.id
            WHERE o.farmer_id = %s
            GROUP BY p.name_en
            ORDER BY total_qty DESC
            LIMIT 3
        """, (farmer_id,))
        top_products_rows = cur.fetchall()
        top_products = [r["name_en"] for r in top_products_rows] or ["Tomato", "Chilli", "Brinjal"]

        cur.close()
        conn.close()

        return jsonify({
            "success": True,
            "data": {
                "total_earnings": float(row["total_earnings"] or 0),
                "pending_payments": 0,
                "active_orders": row["active_orders"] or 0,
                "top_products": top_products,
                "alerts": ["Best price today: Tomato ₹40 /kg"]
            }
        })

    except Exception as e:
        print("Error in /api/farmer/summary:", e)
        return jsonify({"success": False, "message": "Internal server error"}), 500


# =========================================================
# FARMER AI INSIGHTS
# =========================================================
@app.route("/api/farmer/ai-insights/<phone>", methods=["GET"])
def farmer_ai_insights(phone):
    # Dummy Price Prediction
    price_prediction = []
    for crop in ["tomato", "chilli", "brinjal"]:
        predicted_price = holt_linear_trend(market_price_history_manual.get(crop, [10]))
        price_prediction.append({
            "crop": crop.title(),
            "predicted_price": round(predicted_price, 2)
        })

    # Dummy Demand Forecast
    demand_forecast = [
        {"day":"Mon","demand":50},
        {"day":"Tue","demand":70},
        {"day":"Wed","demand":60},
        {"day":"Thu","demand":80},
        {"day":"Fri","demand":65},
        {"day":"Sat","demand":90},
        {"day":"Sun","demand":75},
    ]

    # Crop Recommendations
    crop_recommendations = ["Coriander", "Spinach", "Cabbage"]

    return jsonify({
        "success": True,
        "price_prediction": price_prediction,
        "demand_forecast": demand_forecast,
        "crop_recommendations": crop_recommendations
    })


# =========================================================
# FARMER ORDERS (SOLD PRODUCTS)
# =========================================================
@app.route("/api/farmer/orders/<phone>")
def farmer_orders(phone):
    farmer_id = get_farmer_id(phone)
    if not farmer_id:
        return {"success": True, "data": []}

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT o.id, o.quantity, o.total_price, o.order_status, o.created_at,
               p.name_en
        FROM orders o
        JOIN products p ON o.product_id = p.id
        WHERE o.farmer_id = %s
        ORDER BY o.created_at DESC
    """, (farmer_id,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    data = [{
        "buyer": "Customer",
        "date": r["created_at"].strftime("%Y-%m-%d") if r["created_at"] else "",
        "qty": r["quantity"],
        "price": r["total_price"],
        "status": r["order_status"]
    } for r in rows]

    return {"success": True, "data": data}
# =========================================================
# GROUP BUY OPPORTUNITIES
# =========================================================
@app.route("/api/farmer/group-buys", methods=["GET"])
def farmer_group_buys():
    # Example static group buy data
    group_buys = [
        {"id":1, "title":"Bulk Tomato Seeds – 10% Off", "quantity":100, "price":2000},
        {"id":2, "title":"Fertilizer Discount – Limited Offer", "quantity":50, "price":5000},
        {"id":3, "title":"Organic Chilli – Buy 20kg Get 2kg Free", "quantity":20, "price":6000}
    ]
    return jsonify({"success": True, "group_buys": group_buys})


@app.route("/wholesaler/orders", methods=["GET"])
def get_wholesaler_orders():
    try:
        cur = mysql_conn.cursor(dictionary=True)  # assuming you have mysql_conn set up
        cur.execute("SELECT * FROM orders WHERE customer_phone='wholesaler'")
        orders = cur.fetchall()
        cur.close()
        return {"status": "success", "orders": orders}, 200
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500

@app.route("/api/create-razorpay-order", methods=["POST"])
def create_razorpay_order():
    try:
        data = request.json
        amount = float(data.get("amount", 0))

        order = razorpay_client.order.create({
            "amount": int(amount * 100),  # paise
            "currency": "INR",
            "receipt": f"receipt_{datetime.now().timestamp()}"
        })

        return jsonify(order)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/verify-payment", methods=["POST"])
def verify_payment():
    try:
        data = request.json

        razorpay_client.utility.verify_payment_signature({
            'razorpay_order_id': data['razorpay_order_id'],
            'razorpay_payment_id': data['razorpay_payment_id'],
            'razorpay_signature': data['razorpay_signature']
        })

        return jsonify({"success": True})
    except:
        return jsonify({"success": False}), 400
# =========================================================
# RUN
# =========================================================
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)

