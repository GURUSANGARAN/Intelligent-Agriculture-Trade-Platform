from flask import Blueprint, request, jsonify

farmer_bp = Blueprint("farmer", __name__)

products = []

@farmer_bp.route("/products", methods=["GET"])
def get_products():
    return jsonify(products)

@farmer_bp.route("/products", methods=["POST"])
def add_product():
    data = request.json
    data["id"] = len(products) + 1
    products.append(data)
    return jsonify(data), 201
