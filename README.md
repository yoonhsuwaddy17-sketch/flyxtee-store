# FlyX — Premium Shirt Store (Flask)

- Brand: FlyX | Quote: "Xpress Yourself With FlyX"
- Theme: Charcoal / Black / White
- Currency: Ks only
- Admin URL: `/flyx-admin/` (hidden from customer nav)
- Admin login (default): phone `099999999`, password `admin123`

## Features

### Phase 1
- Product management with 10+ images (auto-resize)
- Search & filter (color, size, price)
- Reviews (1–5 stars)
- Discount codes (%)
- Checkout with Yangon ⇒ COD, Others ⇒ Prepay (KBZPay/WavePay/AyaPay/CB Pay) + screenshot upload
- Order history by phone
- Sales dashboard (Chart.js), admin confirms orders

### Phase 2 (included / baseline)
- Wishlist, Recently Viewed (session)
- Product Compare (session)
- Stock countdown, Size guide popup
- Loyalty points table, Abandoned cart table (baseline)
- Activity log, Role-ready (is_admin / is_staff)
- AR model table (future)
- Security: optional 2FA flag (pyotp) — off by default

## Quick Start

```bash
pip install -r requirements.txt
python app.py
# open http://127.0.0.1:5000
```

## File Uploads
- Product images: `uploads/products/`
- Payment screenshots: `uploads/payments/`

## Notes
- This is a compact baseline intended to run locally or on a small VPS. 
- Extend models and templates for Phase 2 features as needed.
