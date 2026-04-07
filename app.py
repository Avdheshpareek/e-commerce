import os
from datetime import datetime, timezone
from decimal import Decimal
from functools import wraps

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

try:
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError
except ImportError:  # Allows the app to run before dependencies are installed.
    MongoClient = None

    class PyMongoError(Exception):
        pass

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

MONGODB_URI = os.environ.get("MONGODB_URI", "mongodb+srv://avdheshpareek:Avdhesh1@cluster1.rgiosd1.mongodb.net/?appName=cluster1")

MONGODB_DATABASE = os.environ.get("MONGODB_DATABASE", "test")
MONGODB_COLLECTION = os.environ.get("MONGODB_COLLECTION", "delivery_details")
MONGODB_USERS_COLLECTION = os.environ.get("MONGODB_USERS_COLLECTION", "users")

mongo_collection = None
users_collection = None
mongo_error = None

if MONGODB_URI and MongoClient is not None:
    try:
        mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        mongo_client.admin.command("ping")
        mongo_collection = mongo_client[MONGODB_DATABASE][MONGODB_COLLECTION]
        users_collection = mongo_client[MONGODB_DATABASE][MONGODB_USERS_COLLECTION]
        users_collection.create_index("email", unique=True)
    except PyMongoError:
        mongo_collection = None
        users_collection = None
        mongo_error = "Could not connect to MongoDB."
elif MongoClient is None:
    mongo_error = "PyMongo is not installed."
else:
    mongo_error = "MONGODB_URI is not set."


# =========================
# PRODUCTS WITH CATEGORIES
# =========================

PRODUCTS = [{
        "id": 1,
        "name": "Classic T-Shirt",
        "price": Decimal("2300"),
        "description": "Soft cotton t-shirt",
        "image": "/static/images/t-shirt.jpg",
        "category": "clothes",
    },
    {
        "id": 2,
        "name": "Puma Shoes",
        "price": Decimal("1500"),
        "description": "Puma shoes",
        "image": "/static/images/stux-shoe-629643_1920.jpg",
        "category": "shoes",
    },
    {
        "id": 3,
        "name": "Bluetooth Headphones",
        "price": Decimal("2000"),
        "description": "Bluetooth Headphones",
        "image": "/static/images/61RahTQtAqL._AC_UF1000,1000_QL80_.jpg",
        "category": "electronics",
    },
    {
        "id": 4,
        "name": "Python Book",
        "price": Decimal("400"),
        "description": "Python",
        "image": "/static/images/810g00EIY8L._UF1000,1000_QL80_.jpg",
        "category": "books",
    },
    {
        "id": 5,
        "name": "Zebronics Watch",
        "price": Decimal("3600"),
        "description": "Zebronics Watch",
        "image": "/static/images/download (1).jpeg",
        "category": "accessories",
    },{
        "id": 6,
        "name": "Straight Fit Jeans",
        "price": Decimal("2500"),
        "description": "Straight fit jeans",
        "image": "/static/images/pexels-cottonbro-6217728.jpg",
        "category": "clothes",
    },
    {
        "id": 7,
        "name": "Redtape Snecker",
        "price": Decimal("4880"),
        "description": "Redtape Snecker",
        "image": "/static/images/RLL0186_1_1324e335-513d-4206-8e5b-afcfa232da72.webp",
        "category": "shoes",
    },
    {
        "id": 8,
        "name": "Apple Watch",
        "price": Decimal("50000"),
        "description": "Apple Watch",
        "image": "/static/images/download (2).jpeg",
        "category": "accessories",
    },
    {
        "id": 9,
        "name": "Maths",
        "price": Decimal("750"),
        "description": "Maths",
        "image": "/static/images/download (3).jpeg",
        "category": "books",
    },
    {
        "id": 10,
        "name": "Leaf headset",
        "price": Decimal("2800"),
        "description": "Leaf headset",
        "image": "/static/images/download (4).jpeg",
        "category": "electronics",
    },
    {
        "id": 11,
        "name": "Stripped t-shirt",
        "price": Decimal("2200"),
        "description": "Stripped t-shirt",
        "image": "/static/images/download (5).jpeg",
        "category": "clothes",
    },
    {
        "id": 12,
        "name": "Black leather chelsea boots",
        "price": Decimal("3359"),
        "description": "Black leather chelsea boots",
        "image": "/static/images/download (6).jpeg",
        "category": "shoes",
    },
    {
        "id": 13,
        "name": "Fastrack smartwatch",
        "price": Decimal("4800"),
        "description": "Fastrack smartwatch",
        "image": "/static/images/download (7).jpeg",
        "category": "accessories",
    },
    {
        "id": 14,
        "name": "US Polo Shirt",
        "price": Decimal("3500"),
        "description": "US Polo Shirt",
        "image": "/static/images/download (8).jpeg",
        "category": "clothes",
    },
    {
        "id": 15,
        "name": "World Histroy",
        "price": Decimal("500"),
        "description": "World Histroy",
        "image": "/static/images/download (9).jpeg",
        "category": "books",
    }
]
    


# =========================
# HELPERS
# =========================

def get_product(product_id: int):
    return next(
        (product for product in PRODUCTS if product["id"] == product_id),
        None,
    )


def get_cart():
    return session.setdefault("cart", {})


def get_current_user():
    user_email = session.get("user_email")

    if not user_email or users_collection is None:
        return None

    return users_collection.find_one({"email": user_email})


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get("user_email"):
            return redirect(url_for("login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped_view


def build_cart_context():
    cart_data = []
    subtotal = Decimal("0.00")

    for product_id_str, qty in get_cart().items():
        product = get_product(int(product_id_str))

        if not product:
            continue

        line_total = product["price"] * qty
        subtotal += line_total
        cart_data.append(
            {
                "product": product,
                "quantity": qty,
                "line_total": line_total,
            }
        )

    return {
        "cart_items": cart_data,
        "subtotal": subtotal,
        "cart_count": sum(item["quantity"] for item in cart_data),
    }


def build_order_items():
    order_items = []

    for item in build_cart_context()["cart_items"]:
        order_items.append(
            {
                "product_id": item["product"]["id"],
                "name": item["product"]["name"],
                "price": float(item["product"]["price"]),
                "quantity": item["quantity"],
                "line_total": float(item["line_total"]),
            }
        )

    return order_items


def build_order_item_names():
    return [item["name"] for item in build_order_items()]


def save_delivery_details():
    if mongo_collection is None:
        return False, mongo_error or "MongoDB is not configured."

    cart_context = build_cart_context()
    current_user = get_current_user()
    delivery_document = {
        "user_email": current_user["email"] if current_user else None,
        "user_name": current_user["name"] if current_user else None,
        "full_name": request.form.get("full_name", "").strip(),
        "phone": request.form.get("phone", "").strip(),
        "city": request.form.get("city", "").strip(),
        "postal_code": request.form.get("postal_code", "").strip(),
        "address": request.form.get("address", "").strip(),
        "payment_method": request.form.get("payment_method", "").strip(),
        "online_payment_app": request.form.get("online_payment_app", "").strip(),
        "bank_name": request.form.get("bank_name", "").strip(),
        "account_holder_name": request.form.get("account_holder_name", "").strip(),
        "account_number": request.form.get("account_number", "").strip(),
        "ifsc_code": request.form.get("ifsc_code", "").strip(),
        "order_items": build_order_item_names(),
        "order_details": build_order_items(),
        "subtotal": float(cart_context["subtotal"]),
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = mongo_collection.insert_one(delivery_document)
        return True, str(result.inserted_id)
    except PyMongoError:
        return False, "Could not save delivery details to MongoDB."


@app.context_processor
def inject_cart_count():
    cart = get_cart()
    count = sum(cart.values())
    current_user = get_current_user()
    return {
        "cart_count": count,
        "mongo_configured": mongo_collection is not None,
        "mongo_database": MONGODB_DATABASE,
        "mongo_collection_name": MONGODB_COLLECTION,
        "current_user": current_user,
    }


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_email"):
        return redirect(url_for("home"))

    if request.method == "POST":
        if users_collection is None:
            flash(mongo_error or "MongoDB is not configured, so sign up is unavailable.", "error")
            return redirect(url_for("signup"))

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password or not confirm_password:
            flash("Please fill in all sign up fields.", "error")
            return render_template("signup.html", form_data={"name": name, "email": email})

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("signup.html", form_data={"name": name, "email": email})

        if users_collection.find_one({"email": email}):
            flash("An account with this email already exists.", "error")
            return render_template("signup.html", form_data={"name": name, "email": email})

        user_document = {
            "name": name,
            "email": email,
            "password_hash": generate_password_hash(password),
            "created_at": datetime.now(timezone.utc),
        }

        try:
            users_collection.insert_one(user_document)
        except PyMongoError:
            flash("Could not create your account right now.", "error")
            return render_template("signup.html", form_data={"name": name, "email": email})

        session["user_email"] = email
        flash("Account created successfully. You are now logged in.", "success")
        return redirect(url_for("home"))

    return render_template("signup.html", form_data={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_email"):
        return redirect(url_for("home"))

    if request.method == "POST":
        if users_collection is None:
            flash(mongo_error or "MongoDB is not configured, so login is unavailable.", "error")
            return redirect(url_for("login"))

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        next_page = request.form.get("next") or url_for("home")

        user = users_collection.find_one({"email": email})

        if not user or not check_password_hash(user.get("password_hash", ""), password):
            flash("Invalid email or password.", "error")
            return render_template("login.html", next_page=next_page, form_data={"email": email})

        session["user_email"] = user["email"]
        flash("Logged in successfully.", "success")
        return redirect(next_page)

    return render_template("login.html", next_page=request.args.get("next", url_for("home")), form_data={})


@app.post("/logout")
def logout():
    session.pop("user_email", None)
    flash("Logged out successfully.", "success")
    return redirect(url_for("home"))


# =========================
# HOME PAGE
# =========================

@app.route("/")
def home():
    return render_template(
        "index.html",
        products=PRODUCTS,
    )


# =========================
# CATEGORY PAGE
# =========================

@app.route("/category/<name>")
def category(name):

    filtered = [
        p for p in PRODUCTS
        if p["category"] == name
    ]

    return render_template(
        "index.html",
        products=filtered,
    )


# =========================
# CART PAGE
# =========================

@app.route("/cart")
def cart():
    return render_template("cart.html", **build_cart_context())


@app.post("/cart/clear")
def clear_cart():
    session["cart"] = {}
    session.modified = True
    return redirect(url_for("cart"))


@app.post("/cart/remove/<int:product_id>")
def remove_from_cart(product_id):
    cart = get_cart()
    cart.pop(str(product_id), None)
    session.modified = True
    return redirect(url_for("cart"))


# =========================
# ADD TO CART
# =========================

@app.post("/cart/add")
def add_to_cart():

    product_id = int(request.form["product_id"])

    quantity = max(
        1,
        int(request.form.get("quantity", 1)),
    )

    if not get_product(product_id):
        return redirect(url_for("home"))

    cart = get_cart()

    key = str(product_id)

    cart[key] = cart.get(key, 0) + quantity

    session.modified = True

    return redirect(request.referrer or url_for("home"))


# =========================
# UPDATE CART / CHECKOUT
# =========================

@app.post("/cart/update")
def update_cart():
    action = request.form.get("action")
    cart = get_cart()

    for product_id_str, qty_value in request.form.items():
        if not product_id_str.startswith("qty_"):
            continue

        product_id = product_id_str.replace("qty_", "")
        qty = max(0, int(qty_value or 0))

        if qty <= 0:
            cart.pop(product_id, None)
        else:
            cart[product_id] = qty

    session.modified = True

    if action == "checkout":
        if not session.get("user_email"):
            flash("Please login before checkout.", "error")
            return redirect(url_for("login", next=url_for("cart")))

        save_delivery_details()

        session["cart"] = {}

        session.modified = True

        return render_template(
            "checkout_success.html"
        )

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        cart_context = build_cart_context()
        return jsonify(
            {
                "success": True,
                "subtotal": f"{cart_context['subtotal']:.2f}",
                "cart_count": cart_context["cart_count"],
                "cart_items": [
                    {
                        "product_id": item["product"]["id"],
                        "quantity": item["quantity"],
                        "line_total": f"{item['line_total']:.2f}",
                    }
                    for item in cart_context["cart_items"]
                ],
            }
        )

    return redirect(url_for("cart"))


@app.post("/delivery/save")
@login_required
def save_delivery_info():
    saved, details = save_delivery_details()
    status_code = 200 if saved else 500
    return (
        jsonify(
            {
                "success": saved,
                "message": (
                    "Delivery details saved successfully."
                    if saved
                    else details
                ),
                "database": MONGODB_DATABASE,
                "collection": MONGODB_COLLECTION,
                "inserted_id": details if saved else None,
            }
        ),
        status_code,
    )


# =========================
# CHECKOUT DIRECT
# =========================

@app.post("/checkout")
@login_required
def checkout():
    save_delivery_details()

    session["cart"] = {}

    session.modified = True

    return render_template(
        "checkout_success.html"
    )


# =========================
# RUN APP
# =========================

if __name__ == "__main__":
    app.run(debug=True)
