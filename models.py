from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# Association tables
wishlist = db.Table(
    "wishlist",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id")),
    db.Column("product_id", db.Integer, db.ForeignKey("product.id")),
    db.UniqueConstraint("user_id", "product_id", name="uix_wishlist")
)

comparelist = db.Table(
    "comparelist",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id")),
    db.Column("product_id", db.Integer, db.ForeignKey("product.id")),
    db.UniqueConstraint("user_id", "product_id", name="uix_compare")
)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False, unique=False)
    email = db.Column(db.String(120))
    password_hash = db.Column(db.String(255))
    address = db.Column(db.Text)
    city = db.Column(db.String(50))
    is_admin = db.Column(db.Boolean, default=False)
    is_staff = db.Column(db.Boolean, default=False)
    otp_secret = db.Column(db.String(32))  # for 2FA
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    wishlist_products = db.relationship("Product", secondary=wishlist, back_populates="wishlisted_by")
    compare_products = db.relationship("Product", secondary=comparelist, back_populates="compared_by")

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    brand = db.Column(db.String(50), default="FlyX")
    description = db.Column(db.Text)
    price_ks = db.Column(db.Integer, nullable=False)
    stock = db.Column(db.Integer, default=0)
    color = db.Column(db.String(30))
    size = db.Column(db.String(10))  # simple default; can move to variations table
    features = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    images = db.relationship("ProductImage", backref="product", cascade="all,delete", lazy=True)

    wishlisted_by = db.relationship("User", secondary=wishlist, back_populates="wishlist_products")
    compared_by = db.relationship("User", secondary=comparelist, back_populates="compare_products")

class ProductImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    sort_order = db.Column(db.Integer, default=0)

class DiscountCode(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    discount_percent = db.Column(db.Integer, default=0)
    expiry_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)
    min_amount = db.Column(db.Integer, default=0)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_fullname = db.Column(db.String(120), nullable=False)
    user_phone = db.Column(db.String(20), nullable=False)
    user_address = db.Column(db.Text, nullable=False)
    user_city = db.Column(db.String(50), nullable=False)
    payment_type = db.Column(db.String(10))  # COD / Prepay
    payment_proof = db.Column(db.String(255))  # file path
    status = db.Column(db.String(20), default="Pending")
    total_amount = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship("OrderItem", backref="order", cascade="all,delete", lazy=True)
    discount_code = db.Column(db.String(50))
    discount_applied = db.Column(db.Integer, default=0)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    product_name = db.Column(db.String(120))
    price_ks = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, default=1)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    user_name = db.Column(db.String(120), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ActivityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    action = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class LoyaltyPoint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(20), index=True)
    points = db.Column(db.Integer, default=0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

class AbandonedCart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(64), index=True)
    phone = db.Column(db.String(20))
    items_json = db.Column(db.Text)  # JSON dump of cart
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Phase 2 AR Try-On placeholder
class ARModel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    model_url = db.Column(db.String(255))  # .glb/.gltf
    compatible = db.Column(db.Text)  # text notes
