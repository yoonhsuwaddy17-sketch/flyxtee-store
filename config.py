import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'flyx.db')}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER_PRODUCTS = os.path.join(BASE_DIR, "uploads", "products")
    UPLOAD_FOLDER_PAYMENTS = os.path.join(BASE_DIR, "uploads", "payments")
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25MB
    # Feature flags
    ENABLE_2FA = False  # Turn True to enable TOTP 2FA for admin
