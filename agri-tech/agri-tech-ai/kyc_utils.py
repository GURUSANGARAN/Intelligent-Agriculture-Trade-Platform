from flask import Flask, request, jsonify
import os

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route("/submit-kyc", methods=["POST"])
def submit_kyc():
    try:
        full_name = request.form.get("fullName")
        dob = request.form.get("dob")
        address = request.form.get("address")
        id_number = request.form.get("idNumber")

        id_doc = request.files.get("idDocument")
        face_img = request.files.get("faceImage")

        if not all([full_name, dob, address, id_number, id_doc, face_img]):
            return jsonify({"success": False, "message": "Missing fields"}), 400

        # Save uploaded files
        id_doc_path = os.path.join(UPLOAD_FOLDER, id_doc.filename)
        face_img_path = os.path.join(UPLOAD_FOLDER, face_img.filename)
        id_doc.save(id_doc_path)
        face_img.save(face_img_path)

        # TODO: Call your face verification or KYC logic here
        # For now, assume success
        return jsonify({"success": True, "message": "KYC submitted successfully!"})

    except Exception as e:
        print("Error:", e)
        return jsonify({"success": False, "message": str(e)}), 500

if __name__ == "__main__":
    app.run(port=5000, debug=True)
