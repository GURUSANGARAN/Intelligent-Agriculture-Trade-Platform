from flask import Flask, request, jsonify, session
from flask_cors import CORS
import os
import random
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from datetime import datetime, timezone, timedelta
from urllib.parse import unquote
import mysql.connector
from gtts import gTTS
from io import BytesIO
from flask import send_file, request, jsonify
from math import radians, cos, sin, sqrt, atan2
from mysql.connector import errorcode
from flask import send_from_directory
import requests




# -------------------- LOAD ENV --------------------
load_dotenv()
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DB = os.getenv("MYSQL_DB", "farmerdb")

if not GEMINI_KEY:
    raise ValueError("❌ GEMINI_API_KEY not found in .env")
print("Gemini key loaded")

# -------------------- GEMINI CLIENT --------------------
# -------------------- GEMINI CLIENT --------------------
client = None

try:
    # Import the official Google Generative AI library
    import google.generativeai as genai

    # Configure with API key from .env
    if not GEMINI_KEY:
        raise ValueError("❌ GEMINI_API_KEY not found in .env")

    genai.configure(api_key=GEMINI_KEY)

    # Create a model client
    client = genai.GenerativeModel("gemini-2.5-flash")

    print("✅ Gemini client initialized successfully")

except ModuleNotFoundError:
    print("❌ Gemini init failed: google-generativeai package not installed")
    client = None
except Exception as e:
    print(f"❌ Gemini init failed: {e}")
    client = None


# -------------------- FLASK SETUP --------------------
app = Flask(__name__)
CORS(app)
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---------------- CONFIG ----------------
# Replace with your 2Factor free API key
API_KEY ="xm7qQdlLFki0Bu2DRS64r3eZE5OGYhoJW8TIzUbnvaXMtCj9cysorPvjqER4hNLeKWmGXauiY12J7dIp"

SENDER_ID = "FARMER"  # Optional

# Store OTPs temporarily (for demo purposes)
otp_store = {}



# -------------------- HELPER: NEW CONNECTION PER CURSOR --------------------
def get_db_cursor(buffered=True):
    conn = mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB
    )
    return conn.cursor(dictionary=True, buffered=buffered), conn

def normalize_phone(phone: str) -> str:
    if not phone:
        return ""
    return phone.lstrip("+").replace(" ", "")

def build_prompt(message, language):
    if language == "tl":
        return f"You are an agriculture expert assistant. Reply briefly in Tanglish. Question: {message}"
    elif language == "ta":
        return f"You are an agriculture expert assistant. Reply briefly ONLY in Tamil. Question: {message}"
    elif language == "hi":
        return f"You are an agriculture expert assistant. Reply briefly ONLY in Hindi. Question: {message}"
    else:
        return f"You are an agriculture expert assistant. Reply briefly in English. Question: {message}"

# -------------------- TABLE SETUP --------------------
cursor, conn = get_db_cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS otps (
    phone VARCHAR(20) PRIMARY KEY,
    otp VARCHAR(6),
    created_at DATETIME
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS farmers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    phone VARCHAR(20) UNIQUE,
    name VARCHAR(255),
    kyc_status VARCHAR(50),
    submitted_at DATETIME
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS ai_chats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    phone VARCHAR(20),
    message TEXT,
    reply TEXT,
    language VARCHAR(10),
    created_at DATETIME
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS addresses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    street VARCHAR(255),
    city VARCHAR(100),
    zipcode VARCHAR(20)
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS expense (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_phone VARCHAR(20) NOT NULL,
    expense_date DATE NOT NULL,
    category VARCHAR(100),
    amount DECIMAL(10,2) NOT NULL,
    description TEXT,
    FOREIGN KEY (farmer_phone) REFERENCES farmers(phone)
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS crop_master (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(100) UNIQUE,
    crop_duration INT
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS farmer_crops (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_phone VARCHAR(20),
    crop_name VARCHAR(100),
    sowing_date DATE,
    expected_harvest DATE,
    image_url VARCHAR(255)
)
""")
conn.commit()
cursor.close()
conn.close()

cursor, conn = get_db_cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product VARCHAR(255),
    quantity INT,
    price DECIMAL(10,2),
    buyer VARCHAR(255),
    address VARCHAR(255),
    contact VARCHAR(20),
    status ENUM('Pending','Completed','Pending COD','Completed COD') DEFAULT 'Pending',
    paymentMethod ENUM('UPI','Bank Transfer','Wallet','COD') DEFAULT 'UPI',
    transactionId VARCHAR(50),
    commissionPercent DECIMAL(5,2) DEFAULT 5,
    taxPercent DECIMAL(5,2) DEFAULT 2,
    date DATE,
    deliveryAgent VARCHAR(255)
)
""")
conn.commit()
cursor.close()
conn.close()



##
def calculate_distance(lat1, lon1, lat2, lon2):
    # Haversine formula
    R = 6371  # Earth radius in km
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    distance = R * c
    return round(distance, 2)

# -------------------- ROUTES --------------------
@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "OK", "message": "Farmer API running ✅"})




# -------- OTP --------
@app.route("/send-otp", methods=["POST"])
def send_otp():
    phone = request.json.get("phone")
    if not phone:
        return jsonify({"success": False}), 400
    otp = str(random.randint(1000, 9999))
    now = datetime.now(timezone.utc)
    cursor, conn = get_db_cursor()
    cursor.execute(
        "REPLACE INTO otps (phone, otp, created_at) VALUES (%s,%s,%s)",
        (normalize_phone(phone), otp, now)
    )
    conn.commit()
    cursor.close()
    conn.close()
    print(f"[DEV OTP] {otp} for {phone}")
    return jsonify({"success": True})

 
@app.route("/verify-otp", methods=["POST"])
def verify_otp():
    data = request.json
    phone = normalize_phone(data.get("phone"))
    otp = data.get("otp")
    cursor, conn = get_db_cursor()
    cursor.execute("SELECT otp FROM otps WHERE phone=%s", (phone,))
    row = cursor.fetchone()
    if row and row["otp"] == otp:
        cursor.execute("DELETE FROM otps WHERE phone=%s", (phone,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True})
    cursor.close()
    conn.close()
    return jsonify({"success": False}), 400

# -------- KYC --------
@app.route("/farmer/kyc-status/<phone>", methods=["GET"])
def check_kyc_status(phone):
    phone_key = normalize_phone(unquote(phone))
    cursor, conn = get_db_cursor()
    cursor.execute("SELECT kyc_status FROM farmers WHERE phone=%s", (phone_key,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row:
        return jsonify({"success": True, "kyc_status": "NEW"}), 200
    return jsonify({"success": True, "kyc_status": row["kyc_status"]})

# -------- AI CHAT --------
# -------- AI CHAT (IMPROVED FOR NATURAL CROP PRICE REPLIES) --------
@app.route("/api/ai/chat", methods=["POST"])
def ai_chat():
    data = request.json
    message = data.get("message", "")
    language = data.get("language", "en")  # en / ta / hi / tl
    phone = normalize_phone(data.get("phone", ""))

    if not message:
        return jsonify({"reply": "Message required"})

    # Crop keywords for market price detection
    crop_keywords = ["tomato", "onion", "potato", "cabbage", "brinjal"]
    is_crop_query = any(word.lower() in message.lower() for word in crop_keywords)

    lang_map = {"en": "English", "ta": "Tamil", "hi": "Hindi", "tl": "Tanglish"}
    lang_name = lang_map.get(language, "English")

    if is_crop_query:
        prompt = (
            f"You are an agriculture expert assistant. "
            f"Answer naturally in {lang_name}. "
            f"If the user asks about crop prices (like {', '.join(crop_keywords)}), "
            f"reply with typical/current market prices in a friendly way. "
            f"Question: {message}"
        )
    else:
        prompt = f"You are an agriculture expert assistant. Answer naturally in {lang_name}. Question: {message}"

    reply_text = "AI unavailable"

    if client:  # Corrected call
        try:
            res = client.generate_content(prompt)  # <-- FIXED
            reply_text = res.text.strip()

            # Log chat in DB
            cursor, conn = get_db_cursor()
            now = datetime.now(timezone.utc)
            cursor.execute("""
                INSERT INTO ai_chats (phone, message, reply, language, created_at)
                VALUES (%s, %s, %s, %s, %s)
            """, (phone, message, reply_text, language, now))
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            print("AI CHAT ERROR:", e)

    return jsonify({"reply": reply_text})

##multi 
@app.route("/api/ai/chat-multi", methods=["POST"])
def ai_chat_multi():
    import base64
    from googletrans import Translator  # pip install googletrans==4.0.0-rc1
    from gtts import gTTS
    from io import BytesIO

    data = request.json
    message = data.get("message", "").strip()
    language = data.get("language", "en")  # en / ta / hi / tl
    phone = normalize_phone(data.get("phone", ""))

    if not message:
        return jsonify({"success": False, "message": "Message required"}), 400

    # --- Build prompt based on language ---
    lang_prompts = {
        "ta": f"You are an agriculture expert assistant. Reply ONLY in Tamil. Be natural like a Tamil-speaking farmer. Question: {message}",
        "hi": f"You are an agriculture expert assistant. Reply ONLY in Hindi. Question: {message}",
        "tl": f"You are an agriculture expert assistant. Reply briefly in Tanglish. Question: {message}",
        "en": f"You are an agriculture expert assistant. Reply briefly in English. Question: {message}"
    }
    prompt = lang_prompts.get(language, lang_prompts["en"])

    # --- Generate AI reply ---
    reply_text = "AI unavailable"
    if client:
        try:
            res = client.generate_content(prompt)
            reply_text = res.text.strip()

            # --- Log chat in DB ---
            cursor, conn = get_db_cursor()
            now = datetime.now(timezone.utc)
            cursor.execute("""
                INSERT INTO ai_chats (phone, message, reply, language, created_at)
                VALUES (%s, %s, %s, %s, %s)
            """, (phone, message, reply_text, language, now))
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            print("AI CHAT ERROR:", e)

    # --- Translate to Tamil if needed ---
    if language == "ta":
        translator = Translator()
        try:
            # Translate only if reply is in English letters
            if not any("\u0B80" <= c <= "\u0BFF" for c in reply_text):
                translated = translator.translate(reply_text, dest="ta")
                reply_text = translated.text
        except Exception as e:
            print("Translation failed:", e)

    # --- Generate TTS ---
    tts_lang_map = {"en": "en", "ta": "ta", "hi": "hi", "tl": "en"}  # Tanglish -> English pronunciation
    tts_lang = tts_lang_map.get(language, "en")
    try:
        tts = gTTS(text=reply_text, lang=tts_lang)
        audio_bytes = BytesIO()
        tts.write_to_fp(audio_bytes)
        audio_bytes.seek(0)
        audio_base64 = base64.b64encode(audio_bytes.read()).decode("utf-8")
    except Exception as e:
        audio_base64 = None
        print("TTS generation failed:", e)

    return jsonify({
        "success": True,
        "reply_text": reply_text,
        "language": language,
        "audio_base64": audio_base64
    })


    

# -------- ANALYTICS --------
@app.route("/farmer/analytics/<path:phone>", methods=["GET"])
def analytics(phone):
    phone_key = normalize_phone(unquote(phone))
    cursor, conn = get_db_cursor()
    cursor.execute("SELECT * FROM farmers WHERE phone=%s", (phone_key,))
    farmer = cursor.fetchone()
    if not farmer:
        now = datetime.now(timezone.utc)
        cursor.execute(
            "INSERT INTO farmers (phone,name,kyc_status,submitted_at) VALUES (%s,%s,%s,%s)",
            (phone_key, "New Farmer", "PENDING", now)
        )
        conn.commit()
    cursor.close()
    conn.close()
    # Dummy analytics
    temp = random.randint(28, 38)
    humidity = random.randint(40, 80)
    soil_moisture = max(10, min(100, 100 - temp + humidity // 2))
    expected_yield = 20 + round((soil_moisture / 100) * 6)
    market_price = random.randint(2450, 2600)
    seed_cost = 1000
    fertilizer_cost = 800
    labour_cost = 1200
    total_cost = seed_cost + fertilizer_cost + labour_cost
    expected_profit = expected_yield * market_price - total_cost
    return jsonify({
        "success": True,
        "analytics": {
            "soilMoisture": round(soil_moisture),
            "expectedYield": expected_yield,
            "marketPrice": market_price,
            "expenses": {
                "seedCost": seed_cost,
                "fertilizerCost": fertilizer_cost,
                "labourCost": labour_cost,
                "totalCost": total_cost,
                "expectedProfit": expected_profit
            },
            "weather": {"temp": temp, "humidity": humidity}
        }
    })

# -------- EXPENSES --------
@app.route("/farmer/expenses/<phone>", methods=["GET"])
def get_expenses(phone):
    phone_key = normalize_phone(unquote(phone))
    cursor, conn = get_db_cursor()
    cursor.execute("SELECT * FROM expense WHERE farmer_phone=%s ORDER BY expense_date DESC", (phone_key,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify({"success": True, "expenses": rows})

@app.route("/farmer/expense/add", methods=["POST"])
def add_expense():
    try:
        data = request.json
        phone = normalize_phone(data.get("farmer_phone"))
        category = data.get("category", "General")
        amount = float(data.get("amount", 0))
        description = data.get("description", "")
        expense_date_str = data.get("expense_date")
        expense_date = datetime.strptime(expense_date_str, "%Y-%m-%d").date() if expense_date_str else datetime.now().date()
        cursor, conn = get_db_cursor()
        cursor.execute("SELECT phone FROM farmers WHERE phone=%s", (phone,))
        if cursor.fetchone() is None:
            now = datetime.now()
            cursor.execute("INSERT INTO farmers (phone, name, kyc_status, submitted_at) VALUES (%s,%s,%s,%s)",
                           (phone, "New Farmer", "PENDING", now))
            conn.commit()
        cursor.execute("""
            INSERT INTO expense (farmer_phone, expense_date, category, amount, description)
            VALUES (%s,%s,%s,%s,%s)
        """, (phone, expense_date, category, amount, description))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "message": "Expense added"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# -------- FARMER CROPS --------
@app.route("/api/farmer/crop/add", methods=["POST"])
def add_crop():
    try:
        # -------- READ DATA (JSON or FORM) --------
        if request.is_json:
            data = request.get_json()
            phone = normalize_phone(data.get("farmer_phone"))
            crop_name = data.get("crop_name")
            sowing_date_str = data.get("sowing_date")
            image_file = None
        else:
            phone = normalize_phone(request.form.get("farmer_phone"))
            crop_name = request.form.get("crop_name")
            sowing_date_str = request.form.get("sowing_date")
            image_file = request.files.get("image")

        # -------- VALIDATION --------
        if not phone or not crop_name or not sowing_date_str:
            return jsonify({
                "success": False,
                "message": "Missing fields"
            }), 400

        sowing_date = datetime.strptime(sowing_date_str, "%Y-%m-%d").date()

        cursor, conn = get_db_cursor()

        # -------- FETCH / AUTO CREATE CROP --------
        cursor.execute(
            "SELECT crop_duration FROM crop_master WHERE crop_name=%s",
            (crop_name,)
        )
        row = cursor.fetchone()

        if not row:
            # Auto insert unknown crop with default 90 days
            crop_duration = 90
            cursor.execute(
                "INSERT INTO crop_master (crop_name, crop_duration) VALUES (%s,%s)",
                (crop_name, crop_duration)
            )
            conn.commit()
        else:
            crop_duration = row["crop_duration"]

        expected_harvest = sowing_date + timedelta(days=crop_duration)

        # -------- IMAGE (OPTIONAL) --------
        image_filename = None
        if image_file:
            image_filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(UPLOAD_FOLDER, image_filename))

        # -------- INSERT FARMER CROP --------
        cursor.execute("""
            INSERT INTO farmer_crops
            (farmer_phone, crop_name, sowing_date, expected_harvest, image_url)
            VALUES (%s,%s,%s,%s,%s)
        """, (phone, crop_name, sowing_date, expected_harvest, image_filename))

        conn.commit()
        crop_id = cursor.lastrowid

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "crop_id": crop_id,
            "image_url": image_filename
        })

    except Exception as e:
        print("ADD CROP ERROR:", e)
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500




@app.route("/api/farmer/crops/<phone>", methods=["GET"])
def farmer_all_crops(phone):
    phone_key = normalize_phone(unquote(phone))
    cursor, conn = get_db_cursor()
    cursor.execute("""
        SELECT fc.id, fc.crop_name, fc.sowing_date,
               fc.expected_harvest, fc.image_url
        FROM farmer_crops fc
        WHERE fc.farmer_phone = %s
        ORDER BY fc.id DESC
    """, (phone_key,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    crops_list = []
    for r in rows:
        crops_list.append({
            "id": r["id"],
            "crop_name": r["crop_name"],
            "sowingDate": r["sowing_date"].isoformat(),
            "expectedHarvestDate": r["expected_harvest"].isoformat(),
            "image": r["image_url"]
        })

    return jsonify({"success": True, "crops": crops_list})
#analyse
# -------------------- ANALYZE CROP --------------------
# -------------------- ANALYZE CROP --------------------
@app.route("/api/crop/analyze", methods=["POST"])
def analyze_crop():
    try:
        crop_id = request.form.get("crop_id")
        language = request.form.get("language", "en")  # en / ta / hi

        if not crop_id:
            return jsonify({"success": False, "message": "crop_id required"}), 400

        cursor, conn = get_db_cursor()

        # ---------- CHECK CACHE (7 DAYS + SAME LANGUAGE) ----------
        cursor.execute("""
            SELECT ai_tip, ai_confidence, ai_language, ai_updated_at
            FROM farmer_crops
            WHERE id = %s
        """, (crop_id,))
        row = cursor.fetchone()

        if row and row["ai_tip"] and row["ai_language"] == language and row["ai_updated_at"]:
            age_days = (datetime.now() - row["ai_updated_at"]).days
            if age_days < 7:
                cursor.close()
                conn.close()
                return jsonify({
                    "success": True,
                    "tip": row["ai_tip"],
                    "confidence": row["ai_confidence"],
                    "language": row["ai_language"],
                    "cached": True
                })

        # ---------- LANGUAGE-SPECIFIC HEALTHY TIP ----------
        TIPS = {
            "en": "Crop looks healthy",
            "ta": "பயிர் நலமாக உள்ளது",
            "hi": "फसल स्वस्थ दिख रही है"
        }

        tip = TIPS.get(language, TIPS["en"])
        confidence = random.randint(90, 99)  # high confidence for healthy

        now = datetime.now()

        # ---------- SAVE TO DB ----------
        cursor.execute("""
            UPDATE farmer_crops
            SET ai_tip = %s,
                ai_confidence = %s,
                ai_language = %s,
                ai_updated_at = %s
            WHERE id = %s
        """, (tip, confidence, language, now, crop_id))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "tip": tip,
            "confidence": confidence,
            "language": language,
            "cached": False
        })

    except Exception as e:
        print("AI ANALYZE ERROR:", e)
        return jsonify({"success": False, "message": str(e)}), 500



@app.route("/api/delivery/add", methods=["POST"])
def add_delivery():
    try:
        data = request.json
        status = data.get("status", "Ordered")
        address = data.get("address")
        lat = data.get("lat")
        lng = data.get("lng")
        estimated_delivery_str = data.get("estimated_delivery")
        deliveryAgent = data.get("deliveryAgent", "")

        if not address or not lat or not lng or not estimated_delivery_str:
            return jsonify({"success": False, "message": "Missing fields"}), 400

        estimated_delivery = datetime.strptime(estimated_delivery_str, "%Y-%m-%d %H:%M:%S")

        cursor, conn = get_db_cursor()
        cursor.execute("""
            INSERT INTO deliveries (status, address, lat, lng, estimated_delivery, updated_at, deliveryAgent)
            VALUES (%s,%s,%s,%s,%s,NOW(),%s)
        """, (status, address, lat, lng, estimated_delivery, deliveryAgent))
        conn.commit()
        delivery_id = cursor.lastrowid
        cursor.close()
        conn.close()

        return jsonify({"success": True, "delivery_id": delivery_id})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

#delivery location 

@app.route("/delivery/location", methods=["GET"])
def delivery_location():
    try:
        cursor, conn = get_db_cursor()

        # 1️⃣ Fetch deliveries
        cursor.execute("""
            SELECT 
                d.id,
                d.status,
                d.address,
                d.lat,
                d.lng,
                d.estimated_delivery,
                d.updated_at,
                d.deliveryAgent,
                a.name AS agent_name,
                a.lat AS agent_lat,
                a.lng AS agent_lng
            FROM deliveries d
            LEFT JOIN delivery_agents a ON a.delivery_id = d.id
            WHERE d.status != 'Cancelled'
        """)
        deliveries = cursor.fetchall()

        result = []

        for d in deliveries:
            # 2️⃣ Fetch items: if deliveryAgent exists, match by agent, else match by delivery id
            if d["deliveryAgent"]:
                cursor.execute("""
                    SELECT product, quantity, price
                    FROM payments
                    WHERE deliveryAgent=%s AND status != 'Cancelled'
                """, (d["deliveryAgent"],))
            else:
                cursor.execute("""
                    SELECT product, quantity, price
                    FROM payments
                    WHERE deliveryAgent IS NULL AND status != 'Cancelled' AND id=%s
                """, (d["id"],))

            items_rows = cursor.fetchall()
            items = [{"product": x["product"], "quantity": x["quantity"], "price": float(x["price"])} for x in items_rows]

            # 3️⃣ Calculate agent distance
            agent_distance = None
            if d["agent_lat"] and d["lat"]:
                agent_distance = calculate_distance(
                    d["agent_lat"], d["agent_lng"],
                    d["lat"], d["lng"]
                )

            # 4️⃣ Append delivery object
            result.append({
                "id": d["id"],
                "status": d["status"],
                "lat": d["lat"],
                "lng": d["lng"],
                "agent_lat": d["agent_lat"],
                "agent_lng": d["agent_lng"],
                "agent_name": d["agent_name"] or d["deliveryAgent"],
                "agent_distance": agent_distance,
                "address": d["address"],
                "items": items,
                "estimated_delivery": d["estimated_delivery"].isoformat() if d["estimated_delivery"] else None,
                "updated_at": d["updated_at"].isoformat() if d["updated_at"] else None
            })

        cursor.close()
        conn.close()

        return jsonify({"success": True, "data": result})

    except Exception as e:
        return jsonify({"success": False, "message": "Delivery table not available yet", "error": str(e)}), 200

##kyc verfication 
@app.route("/submit-kyc", methods=["POST"])
def submit_kyc():
    try:
        data = request.json
        phone = normalize_phone(data.get("phone"))
        name = data.get("fullName")
        aadhaar = data.get("aadhaar")
        gender = data.get("gender")

        if not phone or not name or not aadhaar:
            return jsonify({"success": False, "message": "Missing required fields"}), 400

        now = datetime.now()

        cursor, conn = get_db_cursor()

        # Check if farmer exists
        cursor.execute("SELECT id FROM farmers WHERE phone=%s", (phone,))
        row = cursor.fetchone()

        if row:
            # Update existing farmer
            cursor.execute("""
                UPDATE farmers
                SET name=%s, kyc_status=%s, submitted_at=%s
                WHERE phone=%s
            """, (name, "PENDING", now, phone))
        else:
            # Insert new farmer
            cursor.execute("""
                INSERT INTO farmers (phone, name, kyc_status, submitted_at)
                VALUES (%s,%s,%s,%s)
            """, (phone, name, "PENDING", now))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"success": True, "message": "KYC submitted successfully"})

    except Exception as e:
        print("SUBMIT KYC ERROR:", e)
        return jsonify({"success": False, "message": str(e)}), 500
##admin user management 
# -------- ADMIN ROUTES --------
#@app.route("/admin/users", methods=["GET"])
#def admin_users():
    cursor, conn = get_db_cursor()

    # ✅ Farmers
    cursor.execute("""
        SELECT 
            id,
            name,
            phone AS contact,   -- show phone for farmers
            'Farmer' AS type,
            kyc_status AS status 
        FROM farmers
    """)
    farmers = cursor.fetchall()

    # ✅ Customers
    cursor.execute("""
        SELECT 
            id,
            name,
            COALESCE(phone, email) AS contact,  -- show phone if exists, else email
            'Customer' AS type,
            '' AS status
        FROM customers
    """)
    customers = cursor.fetchall()

    cursor.close()
    conn.close()

    # Delivery users (if you have a separate table)
    delivery = []

    return jsonify({
        "success": True,
        "farmers": farmers,
        "customers": customers,
        "delivery": delivery
    })

 ##@app.route("/admin/users", methods=["GET"])
##def admin_users():
    cursor, conn = get_db_cursor()

    # Fetch farmers
    cursor.execute("""
        SELECT id, name, phone AS contact, 'Farmer' AS type, kyc_status AS status
        FROM farmers
        ORDER BY id DESC
    """)
    farmers = cursor.fetchall()

    # Fetch customers
    cursor.execute("""
        SELECT id, name, email AS contact, 'Customer' AS type, '' AS status
        FROM customers
        ORDER BY id DESC
    """)
    customers = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify({
        "success": True,
        "farmers": farmers,
        "customers": customers,
        "delivery": []
    })

##@app.route("/admin/users", methods=["GET"])
##def admin_users():
    cursor, conn = get_db_cursor()
    cursor.execute("SELECT id, name, phone AS contact, 'Farmer' AS type, kyc_status AS status FROM farmers")
    farmers = cursor.fetchall()
    cursor.close()
    conn.close()
    customers = []
    delivery = []
    return jsonify({"success": True, "farmers": farmers, "customers": customers, "delivery": delivery})

@app.route("/admin/kyc", methods=["POST"])
def admin_kyc():
    data = request.json
    user_id = data.get("id")
    action = data.get("action")
    if not user_id or action not in ["APPROVED", "REJECTED"]:
        return jsonify({"success": False, "message": "Invalid request"}), 400
    cursor, conn = get_db_cursor()
    cursor.execute("UPDATE farmers SET kyc_status=%s WHERE id=%s", (action, user_id))
    conn.commit()
    cursor.close()
    conn.close()
    print(f"✅ Admin {action} KYC for user_id {user_id}")
    return jsonify({"success": True, "message": f"KYC {action}"})

##latest question chat ai
# -------------------- ADMIN: GET ALL FARMER AI CHATS --------------------
@app.route("/admin/ai-chats", methods=["GET"])
def admin_ai_chats():
    cursor, conn = get_db_cursor()
    try:
        cursor.execute("""
            SELECT id, phone, message, reply, language, created_at
            FROM ai_chats
            ORDER BY created_at DESC
        """)
        rows = cursor.fetchall()
        return jsonify({"success": True, "chats": rows})
    finally:
        cursor.close()
        conn.close()

@app.route("/admin/top-questions", methods=["GET"])
def top_questions():
    cursor, conn = get_db_cursor()
    try:
        cursor.execute("SELECT message FROM ai_chats")
        rows = cursor.fetchall()
        question_count = {}
        for r in rows:
            q = r["message"]
            question_count[q] = question_count.get(q, 0) + 1
        top_q_list = [{"question": k, "count": v} for k, v in question_count.items()]
        top_q_list.sort(key=lambda x: x["count"], reverse=True)
        return jsonify(top_q_list)
    finally:
        cursor.close()
        conn.close()

@app.route("/admin/latest-questions", methods=["GET"])
def latest_questions():
    cursor, conn = get_db_cursor()
    try:
        cursor.execute("""
            SELECT message, created_at
            FROM ai_chats
            ORDER BY created_at DESC
            LIMIT 5
        """)
        rows = cursor.fetchall()
        return jsonify({"success": True, "latestQuestions": rows})
    finally:
        cursor.close()
        conn.close()

##delivery 
# --------- DELIVERY LOCATION ENDPOINT ----------


#delivery 
#payment




# -------- UPDATE PAYMENT STATUS --------
@app.route("/api/payments/<int:payment_id>/status", methods=["PUT"])
def update_payment(payment_id):
    try:
        data = request.json
        status = data.get("status")
        transactionId = data.get("transactionId") or f"TXN{random.randint(10000,99999)}"

        cursor, conn = get_db_cursor()
        cursor.execute("""
            UPDATE payments
            SET status=%s, transactionId=%s
            WHERE id=%s
        """, (status, transactionId, payment_id))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "message": "Payment updated"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# -------- GET NOTIFICATIONS FOR SPECIFIC FARMER PHONE --------
@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    farmer_phone = request.args.get("farmer_phone")
    if not farmer_phone:
        return jsonify({"success": False, "message": "farmer_phone is required"}), 400

    cursor, conn = get_db_cursor()
    cursor.execute("""
        SELECT *
        FROM notifications
        WHERE farmer_phone=%s
        ORDER BY created_at DESC
    """, (farmer_phone,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify({"success": True, "notifications": rows})

@app.route("/api/payments", methods=["GET"])
def get_payments():
    # 1️⃣ Get farmer phone from query params
    farmer_phone = request.args.get("farmer_phone")
    if not farmer_phone:
        return jsonify({"success": False, "message": "Farmer phone missing"}), 400

    cursor, conn = get_db_cursor()

    try:
        # 2️⃣ Fetch payments directly by contact (phone)
        cursor.execute(
            "SELECT id, product, quantity, price, buyer, address, contact, status, paymentMethod, transactionId, date "
            "FROM payments WHERE contact=%s ORDER BY date DESC",
            (farmer_phone,)
        )
        payments = cursor.fetchall()

        # 3️⃣ Convert Decimal to float (if needed for React)
        for p in payments:
            if isinstance(p.get("price"), (int, float)):
                continue
            try:
                p["price"] = float(p["price"])
            except:
                p["price"] = 0.0

        return jsonify({"success": True, "payments": payments})

    finally:
        cursor.close()
        conn.close()
##admin url
# -------- ADMIN: GET ALL PAYMENTS --------
@app.route("/admin/payments", methods=["GET"])
def admin_get_all_payments():
    cursor, conn = get_db_cursor()
    try:
        cursor.execute("""
            SELECT 
                p.id,
                p.product,
                p.quantity,
                p.price,
                p.buyer,
                p.contact,
                p.status,
                p.paymentMethod,
                p.transactionId,
                p.commissionPercent,
                p.taxPercent,
                p.deliveryAgent,
                p.date,
                f.name AS farmer_name,
                f.phone AS farmer_phone
            FROM payments p
            LEFT JOIN farmers f ON f.phone = p.contact
            ORDER BY p.id DESC
        """)
        rows = cursor.fetchall()

        # Decimal → float
        for r in rows:
            r["price"] = float(r["price"])
            r["commissionPercent"] = float(r["commissionPercent"])
            r["taxPercent"] = float(r["taxPercent"])

        return jsonify({"success": True, "payments": rows})
    finally:
        cursor.close()
        conn.close()
@app.route("/payments", methods=["GET"])
def get_all_payments():
    cursor, conn = get_db_cursor()

    cursor.execute("""
        SELECT 
            id,
            product,
            quantity,
            price,
            buyer,
            status,
            farmer_id,
            IFNULL(taxPercent, 5) AS taxPercent,
            IFNULL(commissionPercent, 2) AS commissionPercent
        FROM payments
        ORDER BY id DESC
    """)

    payments = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify(payments)
@app.route("/api/farmer/profile/<phone>")
def farmer_profile(phone):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id, name, phone, city FROM farmers WHERE phone=%s", (phone,))
    farmer = cur.fetchone()
    cur.close()
    conn.close()

    if farmer:
        return jsonify({"success": True, "data": farmer})
    else:
        return jsonify({"success": False, "message": "Farmer not found"}), 404

# -------------------- DELIVERY ENDPOINTS --------------------
@app.route("/delivery/all", methods=["GET"])
def get_all_deliveries():
    try:
        cursor, conn = get_db_cursor()

        # 1️⃣ Fetch all deliveries
        cursor.execute("""
            SELECT 
                d.id AS delivery_id,
                d.status,
                d.address,
                d.lat,
                d.lng,
                d.estimated_delivery,
                d.deliveryAgent
            FROM deliveries d
            ORDER BY d.id DESC
        """)
        deliveries = cursor.fetchall()

        result = []

        for d in deliveries:
            # 2️⃣ Fetch products linked by address
            cursor.execute("""
                SELECT product AS name, quantity, price
                FROM payments
                WHERE address=%s AND status != 'Cancelled'
            """, (d["address"],))
            items_rows = cursor.fetchall()

            items_arr = []
            for item in items_rows:
                items_arr.append({
                    "name": item["name"],
                    "quantity": item["quantity"],
                    "price": float(item["price"]) if item.get("price") else 0
                })

            # 3️⃣ Append delivery object
            result.append({
                "id": d["delivery_id"],
                "status": d["status"],
                "address": d["address"],
                "lat": float(d["lat"]) if d["lat"] else None,
                "lng": float(d["lng"]) if d["lng"] else None,
                "deliveryAgent": d["deliveryAgent"],
                "estimated_delivery": d["estimated_delivery"].isoformat() if d["estimated_delivery"] else None,
                "items": items_arr
            })

        cursor.close()
        conn.close()

        return jsonify({"success": True, "data": result})

    except Exception as e:
        print("DELIVERY FETCH ERROR:", e)
        return jsonify({"success": False, "message": "Failed to fetch deliveries", "error": str(e)})

# -------------------- ADD PRODUCT SIMPLE (FIXED) --------------------


# -------------------- GET DELIVERY LOCATION (FIXED) --------------------

@app.route("/delivery/location", methods=["GET"])
def get_delivery_location():
    try:
        cursor, conn = get_db_cursor()

        # Fetch all deliveries (LEFT JOIN payments)
        cursor.execute("""
            SELECT 
                d.id AS delivery_id,
                d.address,
                d.deliveryAgent,
                d.status,
                d.lat,
                d.lng,
                JSON_ARRAYAGG(JSON_OBJECT(
                    'name', p.product,
                    'quantity', p.quantity,
                    'price', p.price
                )) AS items
            FROM deliveries d
            LEFT JOIN payments p 
                ON p.delivery_id = d.id AND p.status != 'Cancelled'
            WHERE d.status != 'Cancelled'
            GROUP BY d.id
            ORDER BY d.id DESC
        """)
        deliveries_raw = cursor.fetchall()

        import json
        deliveries = []
        for d in deliveries_raw:
            items_list = json.loads(d["items"]) if d["items"] else []
            deliveries.append({
                "id": d["delivery_id"],
                "address": d["address"],
                "status": d["status"],
                "deliveryAgent": d["deliveryAgent"],
                "lat": float(d["lat"]) if d["lat"] else None,
                "lng": float(d["lng"]) if d["lng"] else None,
                "items": items_list
            })

        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": deliveries})

    except Exception as e:
        print("DELIVERY LOCATION ERROR:", e)
        return jsonify({"success": False, "message": "Failed to fetch delivery locations", "error": str(e)})

@app.route("/delivery/create", methods=["POST"])
def create_delivery():
    try:
        data = request.json
        address = data.get("address")
        lat = data.get("lat")
        lng = data.get("lng")
        deliveryAgent = data.get("deliveryAgent", "")
        estimated_delivery_str = data.get("estimated_delivery")

        if not address:
            return jsonify({"success": False, "message": "Address is required"}), 400

        estimated_delivery = datetime.strptime(estimated_delivery_str, "%Y-%m-%d %H:%M:%S") if estimated_delivery_str else datetime.now()

        cursor, conn = get_db_cursor()
        cursor.execute("""
            INSERT INTO deliveries (status, address, lat, lng, estimated_delivery, updated_at, deliveryAgent)
            VALUES (%s,%s,%s,%s,%s,NOW(),%s)
        """, ("Ordered", address, lat, lng, estimated_delivery, deliveryAgent))
        conn.commit()
        delivery_id = cursor.lastrowid
        cursor.close()
        conn.close()

        return jsonify({"success": True, "delivery_id": delivery_id, "message": "Delivery created even without products"})

    except Exception as e:
        print("CREATE DELIVERY ERROR:", e)
        return jsonify({"success": False, "message": str(e)})



@app.route("/add-products-bulk", methods=["POST"])
def add_products_bulk():
    try:
        data = request.json
        products = data.get("products")  # expect a list of product objects
        deliveryAgent = data.get("deliveryAgent", "")
        delivery_id = data.get("delivery_id")  # optional

        if not products or not isinstance(products, list):
            return jsonify({"success": False, "message": "Products list required"}), 400

        cursor, conn = get_db_cursor()
        created_delivery_id = delivery_id

        # ✅ Create a delivery if delivery_id not provided
        if not delivery_id:
            # Take the first product's address as delivery address
            first_address = products[0].get("address")
            if not first_address:
                return jsonify({"success": False, "message": "First product address required for new delivery"}), 400
            cursor.execute("""
                INSERT INTO deliveries (status, address, lat, lng, estimated_delivery, updated_at, deliveryAgent)
                VALUES (%s, %s, %s, %s, NOW(), NOW(), %s)
            """, ("Ordered", first_address, None, None, deliveryAgent))
            conn.commit()
            created_delivery_id = cursor.lastrowid

        inserted_ids = []

        for prod in products:
            product_name = prod.get("product")
            quantity = int(prod.get("quantity", 1))
            price = float(prod.get("price", 0))
            buyer = prod.get("buyer", "")
            address = prod.get("address", "")
            contact = prod.get("contact", "")
            farmer_id = prod.get("farmer_id")

            if not product_name or not address or not farmer_id:
                continue  # skip invalid entries

            cursor.execute("""
                INSERT INTO payments
                (product, quantity, price, buyer, address, contact, status, paymentMethod, transactionId, deliveryAgent, date, delivery_id, farmer_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                product_name, quantity, price, buyer, address, contact,
                "Pending", "COD", f"TXN{random.randint(1000,9999)}", deliveryAgent,
                datetime.now().date(), created_delivery_id, farmer_id
            ))
            conn.commit()
            inserted_ids.append(cursor.lastrowid)

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "delivery_id": created_delivery_id,
            "inserted_payment_ids": inserted_ids,
            "message": f"{len(inserted_ids)} products added successfully"
        })

    except Exception as e:
        print("ADD PRODUCTS BULK ERROR:", e)
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/add-product-simple", methods=["POST"])
def add_multiple_products():
    try:
        data = request.json

        if not data:
            return jsonify({"success": False, "message": "No data provided"}), 400

        # If single product object, wrap into list
        if isinstance(data, dict):
            data = [data]

        cursor, conn = get_db_cursor()
        payment_ids = []
        delivery_id_created = None

        for item in data:
            product_name = item.get("product")
            quantity = int(item.get("quantity", 1))
            price = float(item.get("price", 0))
            buyer = item.get("buyer", "")
            address = item.get("address", "")
            contact = item.get("contact", "")
            deliveryAgent = item.get("deliveryAgent", "")
            delivery_id = item.get("delivery_id")  # optional
            farmer_id = item.get("farmer_id")  # required

            if not product_name or not address or not farmer_id:
                return jsonify({"success": False, "message": "Missing product, address, or farmer_id"}), 400

            # ✅ Create a delivery if delivery_id not provided (first product only)
            if not delivery_id and not delivery_id_created:
                cursor.execute("""
                    INSERT INTO deliveries (status, address, lat, lng, estimated_delivery, updated_at, deliveryAgent)
                    VALUES (%s, %s, %s, %s, NOW(), NOW(), %s)
                """, ("Ordered", address, None, None, deliveryAgent))
                conn.commit()
                delivery_id = cursor.lastrowid
                delivery_id_created = delivery_id
            elif not delivery_id:
                delivery_id = delivery_id_created  # reuse same delivery for other products

            # Insert product linked to delivery
            cursor.execute("""
                INSERT INTO payments
                (product, quantity, price, buyer, address, contact, status, paymentMethod, transactionId, deliveryAgent, date, delivery_id, farmer_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                product_name, quantity, price, buyer, address, contact,
                "Pending", "COD", f"TXN{random.randint(1000,9999)}", deliveryAgent,
                datetime.now().date(), delivery_id, farmer_id
            ))
            conn.commit()
            payment_ids.append(cursor.lastrowid)

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "payment_ids": payment_ids,
            "delivery_id": delivery_id_created,
            "message": "Products added successfully"
        })

    except Exception as e:
        print("ADD PRODUCT ERROR:", e)
        return jsonify({"success": False, "message": str(e)}), 500

## customer 
@app.route("/api/customer/login", methods=["POST"])
def customer_login():
    try:
        data = request.json
        identifier = data.get("identifier")
        password = data.get("password")

        if not identifier or not password:
            return jsonify({"success": False, "message": "All fields are required"}), 400

        cursor, conn = get_db_cursor()

        cursor.execute("""
            SELECT id, name, email, phone
            FROM customers
            WHERE (email=%s OR phone=%s) AND password=%s
        """, (identifier, identifier, password))

        customer = cursor.fetchone()

        cursor.close()
        conn.close()

        if not customer:
            return jsonify({"success": False, "message": "Invalid credentials"}), 401

        return jsonify({
            "success": True,
            "customer": customer
        })

    except Exception as e:
        print("LOGIN ERROR:", e)
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/customer/orders/<phone>")
def get_customer_orders(phone):

    cursor, conn = get_db_cursor()

    cursor.execute("""
        SELECT id,
               created_at,
               order_status,
               total_price,
               quantity,
               address
        FROM orders
        WHERE customer_phone = %s
        ORDER BY created_at DESC
    """, (phone,))

    orders = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify({"orders": orders})
@app.route("/api/customer/wishlist/<phone>")
def get_customer_wishlist(phone):

    cursor, conn = get_db_cursor()

    cursor.execute("""
        SELECT 
            w.id,
            p.id AS product_id,
            p.name_en AS name,
            p.price
        FROM wishlist w
        JOIN products p ON w.product_id = p.id
        WHERE w.customer_phone = %s
    """, (phone,))

    rows = cursor.fetchall()

    wishlist = []
    for r in rows:
        wishlist.append({
            "id": r[0],
            "product_id": r[1],
            "name": r[2],
            "price": float(r[3])
        })

    cursor.close()
    conn.close()

    return {"wishlist": wishlist}

@app.route("/api/customer/add_wishlist", methods=["POST"])
def add_wishlist():

    data = request.json
    phone = data.get("phone")
    product_id = data.get("product_id")

    cursor, conn = get_db_cursor()

    cursor.execute("""
        INSERT INTO wishlist (customer_phone, product_id)
        VALUES (%s,%s)
    """, (phone, product_id))

    conn.commit()

    cursor.close()
    conn.close()

    return {"message": "Wishlist added successfully"}


@app.route("/api/customer/profile", methods=["POST"])
def get_customer_profile():
    data = request.json
    customer_id = data.get("customer_id")

    cursor, conn = get_db_cursor()
    cursor.execute("SELECT name, email, phone, address FROM customers WHERE id=%s", (customer_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404

    return jsonify(user)


@app.route("/api/customer/send-otp", methods=["POST"])
def customer_send_otp():
    phone = request.json.get("phone")
    if not phone:
        return jsonify({"success": False, "message": "Phone required"}), 400

    otp = str(random.randint(1000, 9999))
    now = datetime.now(timezone.utc)

    cursor, conn = get_db_cursor()
    cursor.execute(
        "REPLACE INTO customer_otps (phone, otp, created_at) VALUES (%s,%s,%s)",
        (phone, otp, now)
    )
    conn.commit()
    cursor.close()
    conn.close()

    print(f"[DEV OTP] {otp} for {phone}")  # In production, send via SMS
    return jsonify({"success": True, "message": "OTP sent"})
@app.route("/api/customer/verify-otp", methods=["POST"])
def customer_verify_otp():
    data = request.json
    phone = data.get("phone")
    otp = data.get("otp")

    if not phone or not otp:
        return jsonify({"success": False, "message": "Phone and OTP required"}), 400

    cursor, conn = get_db_cursor()
    cursor.execute("SELECT otp FROM customer_otps WHERE phone=%s", (phone,))
    row = cursor.fetchone()

    if not row or row["otp"] != otp:
        cursor.close()
        conn.close()
        return jsonify({"success": False, "message": "Invalid OTP"}), 400

    # OTP correct → delete it
    cursor.execute("DELETE FROM customer_otps WHERE phone=%s", (phone,))

    # Check if customer exists, else create
    cursor.execute("SELECT id, name, phone FROM customers WHERE phone=%s", (phone,))
    customer = cursor.fetchone()
    if not customer:
        cursor.execute("INSERT INTO customers (name, phone) VALUES (%s,%s)", ("New Customer", phone))
        conn.commit()
        customer_id = cursor.lastrowid
        customer = {"id": customer_id, "name": "New Customer", "phone": phone}

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({"success": True, "customer": customer, "message": "Logged in successfully"})
@app.route("/api/customer/register", methods=["POST"])
def customer_register():
    try:
        data = request.json
        name = data.get("name")
        email = data.get("email")
        password = data.get("password")
        phone = data.get("phone")  # <-- phone included

        if not name or not email or not password or not phone:
            return jsonify({"success": False, "message": "All fields are required"}), 400

        cursor, conn = get_db_cursor()

        # Check if email already exists
        cursor.execute("SELECT id FROM customers WHERE email=%s", (email,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "Email already registered"}), 400

        # Insert new customer
        cursor.execute("""
            INSERT INTO customers (name, email, password, phone, created_at)
            VALUES (%s, %s, %s, %s, NOW())
        """, (name, email, password, phone))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"success": True, "message": "Customer registered successfully"})

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/admin/farmers/pending", methods=["GET"])
def get_pending_farmers():
    cursor.execute("""
        SELECT id, name, phone, aadhaar_file, verified
        FROM farmers
        WHERE verified = FALSE
    """)
    farmers = cursor.fetchall()
    # Convert to list of dicts
    farmer_list = []
    for f in farmers:
        farmer_list.append({
            "id": f[0],
            "name": f[1],
            "phone": f[2],
            "aadhaar_file": f[3],
            "verified": f[4]
        })
    return jsonify(farmer_list)
@app.route("/admin/users", methods=["GET"])
def admin_users():
    cursor, conn = get_db_cursor()

    # Make cursor return dictionaries
    cursor = conn.cursor(dictionary=True)

    # Fetch farmers including Aadhaar file
    cursor.execute("""
        SELECT id, name, phone AS contact, 'Farmer' AS type, kyc_status, aadhaar_file
        FROM farmers
    """)
    farmers = cursor.fetchall()
    farmer_list = []
    for f in farmers:
        farmer_list.append({
            "id": f["id"],
            "name": f["name"],
            "contact": f["contact"],
            "type": f["type"],           # 'Farmer'
            "status": f["kyc_status"],
            "aadhaar_file": f["aadhaar_file"],
        })

    # Fetch customers
    cursor.execute("""
        SELECT id, name, email, phone AS contact, 'Customer' AS type, created_at AS status
        FROM customers
    """)
    customers = cursor.fetchall()
    customer_list = []
    for c in customers:
        customer_list.append({
            "id": c["id"],
            "name": c["name"],
            "contact": c["contact"],
            "type": c["type"],
            "status": c["status"],
        })

    cursor.close()
    conn.close()

    return jsonify({
        "success": True,
        "farmers": farmer_list,
        "customers": customer_list,
        "delivery": []
    })


@app.route("/uploads/<filename>")
def get_upload(filename):
    try:
        # Secure the filename
        safe_filename = secure_filename(filename)
        return send_from_directory(UPLOAD_FOLDER, safe_filename)
    except Exception as e:
        return jsonify({"success": False, "message": f"File not found: {str(e)}"}), 404

@app.route("/api/farmer/crop/delete/<int:id>", methods=["DELETE"])
def delete_crop(id):
    try:
        cursor, conn = get_db_cursor()
        cursor.execute("DELETE FROM farmer_crops WHERE id=%s", (id,))
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})       
# -------------------- RUN --------------------
if __name__ == "__main__":
    print("🚀 Starting Farmer API on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
