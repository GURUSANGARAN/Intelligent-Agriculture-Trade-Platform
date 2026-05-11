from flask import Flask, request, jsonify
from flask_cors import CORS
import razorpay
import mysql.connector
from datetime import datetime
app = Flask(__name__)
CORS(app)
razorpay_client = razorpay.Client(auth=("rzp_test_SfE3UtvvV58hXB", "flx0OKD1fmOqhG9O5euUQbEm"))
# ==============================
# DB CONNECTION
# ==============================
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="123",
        database="farmerdb"
    )

# ==============================
# ADD PRODUCT (B2C + B2B)
# ==============================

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


@app.route("/api/add-product", methods=["POST"])
def add_product():
    try:
        data = request.json
        print("DATA 👉", data)

        conn = get_db_connection()
        cur = conn.cursor()

        # 👇 HANDLE MULTI-LANGUAGE NAME
        name = data.get("name", {})

        name_en = name.get("en")
        name_ta = name.get("ta")
        name_hi = name.get("hi")

        category = data.get("category")
        price = data.get("price")
        stock = data.get("stock")

        is_bulk = data.get("is_bulk", 0)
        min_bulk_quantity = data.get("min_bulk_quantity", 0)

        # 👇 avoid NULL crash
        bulk_price = data.get("bulk_price") or 0

        cur.execute("""
            INSERT INTO products
            (name_en, name_ta, name_hi, category, price, stock,
             is_bulk, min_bulk_quantity, bulk_price)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            name_en, name_ta, name_hi,
            category, price, stock,
            is_bulk, min_bulk_quantity, bulk_price
        ))

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"success": True, "message": "Product added successfully"})

    except Exception as e:
        print("ERROR 👉", e)
        return jsonify({"success": False, "error": str(e)}), 500


# ==============================
# GET ALL BULK PRODUCTS (Simple)
# ==============================
@app.route("/bulk-products", methods=["GET"])
def bulk_products():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT id, name_en, name_ta, name_hi,
               category, bulk_price, min_bulk_quantity
        FROM products
        WHERE is_bulk = 1
    """)

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return jsonify(rows)


# ==============================
# GET BULK PRODUCTS (FOR UI)
# ==============================
@app.route("/wholesaler/products", methods=["GET"])
def get_bulk_products():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT id, name_en, name_ta, name_hi, category,
               bulk_price, min_bulk_quantity
        FROM products
        WHERE is_bulk = 1
    """)

    rows = cur.fetchall()

    cur.close()
    conn.close()

    # 👇 Convert to object format for React
    for r in rows:
        r["name"] = {
            "en": r.pop("name_en") or "",
            "ta": r.pop("name_ta") or "",
            "hi": r.pop("name_hi") or ""
        }

    return jsonify(rows)


# ==============================
# PLACE BULK ORDER
# ==============================
@app.route("/wholesaler/order", methods=["POST"])
def place_bulk_order():
    try:
        data = request.json

        product_id = data.get("product_id")
        quantity = int(data.get("quantity", 0))

        if not product_id or quantity < 1:
            return jsonify({"success": False, "message": "Invalid data"}), 400

        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        # 👇 Get product
        cur.execute("""
            SELECT bulk_price, min_bulk_quantity
            FROM products
            WHERE id=%s
        """, (product_id,))
        product = cur.fetchone()

        if not product:
            return jsonify({"success": False, "message": "Product not found"}), 404

        if quantity < product["min_bulk_quantity"]:
            return jsonify({
                "success": False,
                "message": f"Minimum {product['min_bulk_quantity']} kg required"
            }), 400

        total_price = quantity * product["bulk_price"]

        # 👇 Insert order
        cur.execute("""
            INSERT INTO orders (product_id, quantity, total_price, customer_phone)
            VALUES (%s, %s, %s, %s)
        """, (product_id, quantity, total_price, "wholesaler"))

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({
            "success": True,
            "message": "Bulk order placed",
            "total_price": total_price
        })

    except Exception as e:
        print("ERROR 👉", e)
        return jsonify({"success": False, "error": str(e)}), 500


# ==============================
# DELETE PRODUCT
# ==============================
@app.route("/api/delete-product/<int:id>", methods=["POST"])
def delete_product(id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM products WHERE id=%s", (id,))
    conn.commit()

    cur.close()
    conn.close()

    return jsonify({"message": "Product deleted"})

@app.route("/api/calc-price", methods=["POST"])
def calc_price():
    try:
        data = request.json

        base_price = float(data.get("price"))
        weight = float(data.get("weight"))
        mode = data.get("mode")  # b2c / b2b

        # ✅ DEFAULT (B2C)
        final_price_per_kg = base_price

        # ✅ B2B DISCOUNT
        if mode == "b2b":
            final_price_per_kg = base_price * 0.9   # 10% discount

        total_price = final_price_per_kg * weight

        # ✅ ROUND
        final_price_per_kg = round(final_price_per_kg, 2)
        total_price = round(total_price, 2)

        return jsonify({
            "price_per_kg": final_price_per_kg,
            "total_price": total_price
        })

    except Exception as e:
        print("ERROR 👉", e)
        return jsonify({"error": str(e)}), 500

## orders 
# ==============================
# GET WHOLESALER ORDERS
# ==============================

##paymnt 

# ==============================
# PAY FOR BULK ORDER (COD or ONLINE)
# ==============================
# ==============================
# PAY / PLACE BULK ORDER (COD or ONLINE)
# ==============================

@app.route("/wholesaler/orders/<int:product_id>/pay", methods=["POST"])
def pay_bulk_order(product_id):
    try:
        data = request.json

        wholesaler_id = data.get("wholesaler_id")
        quantity = int(data.get("quantity", 0))
        payment_type = data.get("payment_type")
        upi_id = data.get("upi_id")
        address = data.get("address")  

        if not product_id or quantity < 1 or not wholesaler_id or not address:
            return jsonify({"success": False, "message": "Invalid request"}), 400

        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        # GET PRODUCT
        cur.execute("""
            SELECT bulk_price, min_bulk_quantity
            FROM products
            WHERE id=%s
        """, (product_id,))
        product = cur.fetchone()

        if not product:
            return jsonify({"success": False, "message": "Product not found"}), 404

        if quantity < product["min_bulk_quantity"]:
            return jsonify({
                "success": False,
                "message": f"Minimum {product['min_bulk_quantity']} kg required"
            }), 400

        total_price = quantity * product["bulk_price"]

        # INSERT ORDER
        cur.execute("""
            INSERT INTO orders 
            (product_id, quantity, total_price, customer_phone, order_status, payment_type, upi_id, address)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            product_id,
            quantity,
            total_price,
            "wholesaler",
            "Paid" if payment_type == "ONLINE" else "Pending",
            payment_type,
            upi_id if payment_type == "ONLINE" else None,
            address
        ))

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({
            "success": True,
            "message": "Order placed successfully",
            "total_price": total_price
        })

    except Exception as e:
        print("ERROR 👉", e)
        return jsonify({"success": False, "message": str(e)}), 500

# ================= GET ORDERS =================
@app.route("/wholesaler/orders", methods=["GET"])
def get_orders():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT o.id, o.product_id, o.quantity, o.total_price, 
               o.order_status, o.created_at,
               o.address,
               p.name_en as product_name
        FROM orders o
        JOIN products p ON o.product_id = p.id
        WHERE o.customer_phone = %s
        ORDER BY o.created_at DESC
    """, ("wholesaler",))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    for r in rows:
        if r["created_at"]:
            r["created_at"] = r["created_at"].strftime("%Y-%m-%d %H:%M:%S")

    return jsonify(rows)
##### phone number
# ==============================
# WHLESALER REGISTER
# ==============================
# WHLESALER REGISTER
# ===== WHOLESALER REGISTER =====
@app.route("/api/wholesaler/register", methods=["POST"])
def register_wholesaler():
    data = request.json
    name = data.get("name")
    phone = data.get("phone")
    password = data.get("password")
    email = data.get("email") or ""

    if not name or not phone or not password:
        return jsonify({"success": False, "message": "Name, phone & password required"}), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        # Check duplicate phone
        cur.execute("SELECT id FROM wholesalers WHERE phone=%s", (phone,))
        if cur.fetchone():
            return jsonify({"success": False, "message": "Phone already registered"}), 400

        # Insert
        cur.execute(
            "INSERT INTO wholesalers (name, phone, password, email) VALUES (%s,%s,%s,%s)",
            (name, phone, password, email)
        )
        conn.commit()

        # Return inserted user
        cur.execute("SELECT id, name, phone, email FROM wholesalers WHERE phone=%s", (phone,))
        user = cur.fetchone()

        cur.close()
        conn.close()
        return jsonify({"success": True, "data": user, "message": "Registered successfully ✅"})

    except Exception as e:
        print("ERROR 👉", e)
        return jsonify({"success": False, "message": str(e)}), 500


##login

@app.route("/api/wholesaler/login", methods=["POST"])
def login_wholesaler():
    data = request.json
    phone = data.get("phone")
    password = data.get("password")

    if not phone or not password:
        return jsonify({"success": False, "message": "Phone & password required"}), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT id, name, phone, email FROM wholesalers WHERE phone=%s AND password=%s",
            (phone, password)
        )
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user:
            token = f"demo-token-{user['id']}"  # placeholder token
            user["token"] = token
            return jsonify({"success": True, "data": user})
        else:
            return jsonify({"success": False, "message": "Invalid phone or password"}), 401

    except Exception as e:
        print("ERROR 👉", e)
        return jsonify({"success": False, "message": str(e)}), 500






# ==============================
# GET PROFILE
# ==============================
@app.route("/api/wholesaler/profile/<int:id>", methods=["GET"])
def get_profile(id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT id, name, phone, email, location FROM wholesalers WHERE id=%s", (id,))
    user = cur.fetchone()

    cur.close()
    conn.close()

    if user:
        return jsonify({"success": True, "data": user})
    else:
        return jsonify({"success": False, "message": "User not found"}), 404


# ==============================
# UPDATE PROFILE
# ==============================
@app.route("/api/wholesaler/profile/<int:id>", methods=["PUT"])
def update_profile(id):
    try:
        data = request.json

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            UPDATE wholesalers
            SET name=%s, email=%s, phone=%s, location=%s
            WHERE id=%s
        """, (
            data.get("name"),
            data.get("email"),
            data.get("phone"),
            data.get("location"),
            id
        ))

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"success": True, "message": "Profile updated"})

    except Exception as e:
        print("ERROR 👉", e)
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/create-razorpay-order", methods=["POST"])
def create_razorpay_order():
    try:
        data = request.json

        if not data:
            return jsonify({"error": "No data received"}), 400

        amount = data.get("amount")

        if not amount:
            return jsonify({"error": "Amount is required"}), 400

        amount = float(amount)

        if amount <= 0:
            return jsonify({"error": "Invalid amount"}), 400

        order = razorpay_client.order.create({
            "amount": int(amount * 100),  # paise
            "currency": "INR",
            "receipt": f"receipt_{int(datetime.now().timestamp())}"
        })

        return jsonify(order)

    except Exception as e:
        print("RAZORPAY ERROR 👉", e)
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


@app.route("/api/wholesaler/calc-final-price", methods=["POST"])
def calc_final_price():
    try:
        data = request.json

        product_name = (data.get("product") or "").lower()
        weight = float(data.get("quantity", 0))

        if weight <= 0:
            return jsonify({"error": "Invalid quantity"}), 400

        # 1. Get price history
        prices = market_price_history_manual.get(product_name)

        if not prices:
            return jsonify({"error": "Product not found"}), 404

        # 2. Holt prediction ONLY
        predicted_price = holt_linear_trend(prices)

        # 3. Final price per kg = predicted price
        price_per_kg = predicted_price

        # 4. Total price
        total_price = price_per_kg * weight

        return jsonify({
            "product": product_name,
            "predicted_price_per_kg": round(price_per_kg, 2),
            "total_price": round(total_price, 2)
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500       

def holt_linear_trend(series, alpha=0.8, beta=0.2):
    if len(series) < 2:
        return series[0]

    level = series[0]
    trend = series[1] - series[0]

    for value in series[1:]:
        prev_level = level

        # update level
        level = alpha * value + (1 - alpha) * (level + trend)

        # update trend
        trend = beta * (level - prev_level) + (1 - beta) * trend

    # forecast next value
    return level + trend
# ==============================
# RUN SERVER
# ==============================
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=7000, debug=True)