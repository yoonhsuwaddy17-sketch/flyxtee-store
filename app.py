import os, json, uuid, io
from datetime import datetime, date
from PIL import Image
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import db, Product, ProductImage, DiscountCode, Order, OrderItem, Review, User, ActivityLog, LoyaltyPoint, AbandonedCart
from config import Config

ALLOWED_EXT = {"png","jpg","jpeg","webp"}

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    with app.app_context():
        db.create_all()
        #seed_admin_if_empty()
    return app

app = create_app()

def seed_admin_if_empty():
    if not User.query.filter_by(is_admin=True).first():
        admin = User(full_name="Admin", phone="099999999", email="admin@flyx.local",
                     password_hash=generate_password_hash("admin123"), is_admin=True)
        db.session.add(admin)
        db.session.commit()

def save_image(file_storage, target_dir, max_width=1200):
    fname = secure_filename(file_storage.filename)
    ext = fname.rsplit(".",1)[-1].lower()
    if ext not in ALLOWED_EXT: 
        raise ValueError("Invalid file type")
    os.makedirs(target_dir, exist_ok=True)
    out_name = f"{uuid.uuid4().hex}.{ext}"
    out_path = os.path.join(target_dir, out_name)
    # Resize
    img = Image.open(file_storage.stream).convert("RGB")
    w,h = img.size
    if w > max_width:
        ratio = max_width / float(w)
        img = img.resize((int(w*ratio), int(h*ratio)))
    img.save(out_path, quality=88)
    return out_name

@app.context_processor
def inject_globals():
    return {"brand_name":"FlyX", "brand_quote":"Xpress Yourself With FlyX"}

@app.route("/")
def index():
    # Recently viewed from session
    recent_ids = session.get("recent", [])[-6:][::-1]
    recent = Product.query.filter(Product.id.in_(recent_ids)).all() if recent_ids else []
    products = Product.query.order_by(Product.created_at.desc()).limit(12).all()
    return render_template("index.html", products=products, recent=recent)

@app.route("/shop")
def shop():
    q = request.args.get("q","").strip()
    color = request.args.get("color","")
    size = request.args.get("size","")
    minp = request.args.get("min","")
    maxp = request.args.get("max","")
    qs = Product.query
    if q:
        like = f"%{q}%"
        qs = qs.filter(Product.name.ilike(like) | Product.description.ilike(like) | Product.brand.ilike(like))
    if color:
        qs = qs.filter_by(color=color)
    if size:
        qs = qs.filter_by(size=size)
    if minp.isdigit():
        qs = qs.filter(Product.price_ks >= int(minp))
    if maxp.isdigit():
        qs = qs.filter(Product.price_ks <= int(maxp))
    products = qs.order_by(Product.created_at.desc()).all()
    return render_template("shop.html", products=products, q=q)

@app.route("/product/<int:pid>")
def product_detail(pid):
    p = Product.query.get_or_404(pid)
    # track recently viewed
    recent = session.get("recent", [])
    if pid in recent: recent.remove(pid)
    recent.append(pid)
    session["recent"] = recent[-20:]
    reviews = Review.query.filter_by(product_id=pid).order_by(Review.created_at.desc()).all()
    return render_template("product_detail.html", p=p, reviews=reviews)

@app.route("/flyx-admin/login", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        phone = request.form.get("phone","")
        password = request.form.get("password","")
        user = User.query.filter_by(phone=phone, is_admin=True).first()
        if user and check_password_hash(user.password_hash, password):
            session["admin_id"] = user.id
            ActivityLog(user_id=user.id, action="Admin Login")
            db.session.commit()
            return redirect(url_for("admin_dashboard"))
        flash("Invalid credentials","danger")
    return render_template("admin/login.html")

def admin_required(fn):
    from functools import wraps
    @wraps(fn)
    def wrapper(*a, **kw):
        if not session.get("admin_id"):
            return redirect(url_for("admin_login"))
        return fn(*a, **kw)
    return wrapper

@app.route("/flyx-admin/")
@admin_required
def admin_dashboard():
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_k = db.session.query(db.func.coalesce(db.func.sum(Order.total_amount),0)).scalar()
    latest_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    return render_template("admin/dashboard.html", total_products=total_products, total_orders=total_orders, total_k=total_k, latest_orders=latest_orders)

@app.route("/flyx-admin/products")
@admin_required
def admin_products():
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template("admin/products.html", products=products)

@app.route("/flyx-admin/products/new", methods=["GET","POST"])
@admin_required
def admin_product_new():
    if request.method == "POST":
        name = request.form.get("name"); price = int(request.form.get("price") or 0)
        desc = request.form.get("description"); stock = int(request.form.get("stock") or 0)
        color = request.form.get("color"); size = request.form.get("size")
        p = Product(name=name, price_ks=price, description=desc, stock=stock, color=color, size=size)
        db.session.add(p); db.session.commit()
        files = request.files.getlist("images")
        if len(files) < 10:
            flash("Upload at least 10 images.","danger")
            db.session.delete(p); db.session.commit()
            return redirect(request.url)
        for idx, f in enumerate(files):
            if not f or f.filename == "": continue
            filename = save_image(f, app.config["UPLOAD_FOLDER_PRODUCTS"])
            img = ProductImage(product_id=p.id, image_path=f"uploads/products/{filename}", sort_order=idx)
            db.session.add(img)
        db.session.commit()
        flash("Product created.","success")
        return redirect(url_for("admin_products"))
    return render_template("admin/product_form.html", p=None)

@app.route("/flyx-admin/products/<int:pid>/edit", methods=["GET","POST"])
@admin_required
def admin_product_edit(pid):
    p = Product.query.get_or_404(pid)
    if request.method == "POST":
        p.name = request.form.get("name"); p.price_ks = int(request.form.get("price") or 0)
        p.description = request.form.get("description"); p.stock = int(request.form.get("stock") or 0)
        p.color = request.form.get("color"); p.size = request.form.get("size")
        files = request.files.getlist("images")
        for idx, f in enumerate(files):
            if f and f.filename:
                filename = save_image(f, app.config["UPLOAD_FOLDER_PRODUCTS"])
                img = ProductImage(product_id=p.id, image_path=f"uploads/products/{filename}", sort_order=idx)
                db.session.add(img)
        db.session.commit()
        flash("Product updated.","success")
        return redirect(url_for("admin_products"))
    return render_template("admin/product_form.html", p=p)

@app.route("/flyx-admin/products/<int:imgid>/delete-image", methods=["POST"])
@admin_required
def delete_image(imgid):
    img = ProductImage.query.get_or_404(imgid)
    db.session.delete(img)
    db.session.commit()
    flash("Image deleted","info")
    return redirect(request.referrer or url_for("admin_products"))

@app.route("/cart/add/<int:pid>", methods=["POST"])
def cart_add(pid):
    qty = int(request.form.get("qty") or 1)
    cart = session.get("cart", {})
    cart[str(pid)] = cart.get(str(pid), 0) + qty
    session["cart"] = cart
    return redirect(url_for("cart_view"))

@app.route("/cart")
def cart_view():
    cart = session.get("cart", {})
    items = []
    subtotal = 0
    for pid, qty in cart.items():
        p = Product.query.get(int(pid))
        if not p: continue
        items.append({"p": p, "qty": qty})
        subtotal += p.price_ks * qty
    code = session.get("code")
    discount_k = 0
    if code:
        dc = DiscountCode.query.filter_by(code=code, is_active=True).first()
        if dc and (not dc.expiry_date or dc.expiry_date >= date.today()) and subtotal >= dc.min_amount:
            discount_k = int(subtotal * (dc.discount_percent/100))
    total = max(0, subtotal - discount_k)
    return render_template("cart.html", items=items, subtotal=subtotal, total=total, discount_k=discount_k, code=code)

@app.route("/apply-code", methods=["POST"])
def apply_code():
    code = request.form.get("code","").strip().upper()
    session["code"] = code
    return redirect(url_for("cart_view"))

@app.route("/checkout", methods=["GET","POST"])
def checkout():
    cart = session.get("cart", {})
    if not cart:
        flash("Your cart is empty.","info"); return redirect(url_for("shop"))
    if request.method == "POST":
        fullname = request.form.get("full_name"); phone = request.form.get("phone"); city = request.form.get("city")
        address = request.form.get("address")
        payment_type = "COD" if city.strip().lower() in ("yangon","ရန်ကုန်","yangon region") else "Prepay"
        proof_path = None
        if payment_type == "Prepay":
            proof = request.files.get("payment_proof")
            if not proof or proof.filename == "":
                flash("Please upload payment screenshot for prepayment.","danger")
                return redirect(request.url)
            fname = save_image(proof, app.config["UPLOAD_FOLDER_PAYMENTS"], max_width=1200)
            proof_path = f"uploads/payments/{fname}"
        # compute totals
        items=[]; subtotal=0
        for pid, qty in cart.items():
            p = Product.query.get(int(pid))
            if not p: continue
            items.append((p, qty)); subtotal += p.price_ks * qty
        discount_k = 0; code = session.get("code")
        if code:
            dc = DiscountCode.query.filter_by(code=code, is_active=True).first()
            if dc and (not dc.expiry_date or dc.expiry_date >= date.today()) and subtotal >= dc.min_amount:
                discount_k = int(subtotal * (dc.discount_percent/100))
        total = max(0, subtotal - discount_k)
        order = Order(
            user_fullname=fullname, user_phone=phone, user_address=address, user_city=city,
            payment_type=payment_type, payment_proof=proof_path, status="Pending",
            total_amount=total, discount_code=code, discount_applied=discount_k
        )
        db.session.add(order); db.session.commit()
        for p, qty in items:
            db.session.add(OrderItem(order_id=order.id, product_id=p.id, product_name=p.name, price_ks=p.price_ks, quantity=qty))
        db.session.commit()
        session.pop("cart", None)
        flash("Order placed! Admin will confirm by phone.","success")
        return redirect(url_for("order_status", oid=order.id))
    return render_template("checkout.html")

@app.route("/order/<int:oid>")
def order_status(oid):
    order = Order.query.get_or_404(oid)
    return render_template("order_status.html", order=order)

@app.route("/my-orders", methods=["GET","POST"])
def my_orders():
    orders=None
    if request.method=="POST":
        phone = request.form.get("phone","").strip()
        orders = Order.query.filter_by(user_phone=phone).order_by(Order.created_at.desc()).all()
    return render_template("my_orders.html", orders=orders)

@app.route("/review/<int:pid>", methods=["POST"])
def add_review(pid):
    name = request.form.get("name"); rating = int(request.form.get("rating") or 5); comment = request.form.get("comment")
    r = Review(product_id=pid, user_name=name, rating=rating, comment=comment)
    db.session.add(r); db.session.commit()
    flash("Thanks for your review!","success")
    return redirect(url_for("product_detail", pid=pid))

# Admin: Orders
@app.route("/flyx-admin/orders")
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin/orders.html", orders=orders)

@app.route("/flyx-admin/orders/<int:oid>/status", methods=["POST"])
@admin_required
def admin_set_status(oid):
    order = Order.query.get_or_404(oid)
    status = request.form.get("status")
    if status in ["Pending","Pre-Order","Confirmed","Shipped","Completed","Cancelled"]:
        order.status = status
        db.session.commit()
        flash("Status updated","success")
    return redirect(url_for("admin_orders"))

# Admin: Discount
@app.route("/flyx-admin/discounts", methods=["GET","POST"])
@admin_required
def admin_discounts():
    if request.method=="POST":
        code = request.form.get("code","").upper().strip()
        percent = int(request.form.get("percent") or 0)
        min_amount = int(request.form.get("min_amount") or 0)
        expiry = request.form.get("expiry") or None
        expiry_date = datetime.strptime(expiry, "%Y-%m-%d").date() if expiry else None
        d = DiscountCode(code=code, discount_percent=percent, min_amount=min_amount, expiry_date=expiry_date, is_active=True)
        db.session.add(d); db.session.commit()
        flash("Discount code added","success")
        return redirect(url_for("admin_discounts"))
    codes = DiscountCode.query.order_by(DiscountCode.id.desc()).all()
    return render_template("admin/discounts.html", codes=codes)

# Admin: Reports (simple)
@app.route("/flyx-admin/reports")
@admin_required
def admin_reports():
    # totals by month
    rows = db.session.execute(db.text("""
        SELECT strftime('%Y-%m', created_at) as ym, SUM(total_amount) as total
        FROM "order" GROUP BY ym ORDER BY ym DESC LIMIT 12
    """)).mappings().all()
    chart = {"labels":[r["ym"] for r in rows][::-1], "data":[int(r["total"] or 0) for r in rows][::-1]}
    top = db.session.execute(db.text("""
        SELECT product_name, SUM(quantity) as qty FROM order_item GROUP BY product_name ORDER BY qty DESC LIMIT 5
    """)).mappings().all()
    return render_template("admin/reports.html", chart=json.dumps(chart), top=top)

# Static for uploads (dev)
@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory("uploads", filename)

if __name__ == "__main__":
    app.run(debug=True)
