from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# TEMP in-memory storage
kyc_list = []

@app.route("/")
def home():
    return jsonify({
        "status": "OK",
        "message": "Farmer API running ✅"
    })

# ---------------- Farmer submits KYC ----------------
@app.route("/submit-kyc", methods=["POST"])
def submit_kyc():
    data = request.json

    kyc = {
        "name": data.get("fullName") or data.get("name"),
        "aadhaar": data.get("aadhaar"),
        "gender": data.get("gender"),
        "phone": data.get("phone"),
        "status": "PENDING"
    }

    kyc_list.append(kyc)
    return jsonify({"message": "KYC submitted successfully"})

# ---------------- Admin: View all KYC ----------------
@app.route("/admin/kyc", methods=["GET"])
def get_all_kyc():
    return jsonify(kyc_list)

# ---------------- Admin: Approve ----------------
@app.route("/admin/kyc/approve", methods=["POST"])
def approve_kyc():
    phone = request.json.get("phone")
    for kyc in kyc_list:
        if kyc["phone"] == phone:
            kyc["status"] = "APPROVED"
            return jsonify({"message": "KYC approved"})
    return jsonify({"message": "User not found"}), 404

# ---------------- Admin: Reject ----------------
@app.route("/admin/kyc/reject", methods=["POST"])
def reject_kyc():
    phone = request.json.get("phone")
    for kyc in kyc_list:
        if kyc["phone"] == phone:
            kyc["status"] = "REJECTED"
            return jsonify({"message": "KYC rejected"})
    return jsonify({"message": "User not found"}), 404


if __name__ == "__main__":
    app.run(debug=True)
