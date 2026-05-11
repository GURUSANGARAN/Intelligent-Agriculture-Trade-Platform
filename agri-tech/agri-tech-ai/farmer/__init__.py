from flask import Flask
from flask_cors import CORS
from .routes import farmer_bp

app = Flask(__name__)
CORS(app)  # allow requests from React frontend

# Register blueprint with prefix
app.register_blueprint(farmer_bp, url_prefix="/api/farmer")

if __name__ == "__main__":
    app.run(debug=True)
