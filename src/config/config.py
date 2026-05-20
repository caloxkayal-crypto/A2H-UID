"""
A2H CORPORATION — Central Configuration
All secrets are loaded from environment variables for Railway.com deployment.
"""
import os
import base64

# ─── AES Keys ────────────────────────────────────────────────────────────────
AES_CONFIG = {
    "key_base64": os.environ.get("AES_KEY_B64", "WWcmdGMlREV1aDYlWmNeOA=="),
    "iv_base64":  os.environ.get("AES_IV_B64",  "Nm95WkRyMjJFM3ljaGpNJQ=="),
    "use_base64": True,
}

# ─── Firebase ─────────────────────────────────────────────────────────────────
FIREBASE_URL = os.environ.get(
    "FIREBASE_URL",
    "https://axc-corp-default-rtdb.asia-southeast1.firebasedatabase.app/users.json"
)

# ─── Proxy / Server ───────────────────────────────────────────────────────────
# On Railway, PORT is the only public port — mitmproxy listens on it.
# Flask API runs on PORT+1 internally (not public, used for health/device-info).
_RAILWAY_PORT = int(os.environ.get("PORT", "8080"))
PROXY_PORT    = _RAILWAY_PORT                               # mitmproxy = public port
API_PORT      = int(os.environ.get("API_PORT", str(_RAILWAY_PORT + 1)))  # Flask internal
PROXY_HOST    = os.environ.get("PROXY_HOST", "0.0.0.0")

# Public Railway domain (set this in Railway Variables tab)
# e.g.  RAILWAY_PUBLIC_DOMAIN=your-service.up.railway.app
RAILWAY_PUBLIC_DOMAIN = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "")

# ─── UID whitelist refresh interval (seconds) ─────────────────────────────────
UID_REFRESH_INTERVAL = int(os.environ.get("UID_REFRESH_INTERVAL", "300"))

# ─── Anti-blacklist settings ──────────────────────────────────────────────────
# How many requests before forcing a new device identity
IDENTITY_ROTATE_EVERY = int(os.environ.get("IDENTITY_ROTATE_EVERY", "1"))  # rotate every request

# ─── Branding ─────────────────────────────────────────────────────────────────
BRAND_NAME = "A2H CORPORATION"
BYPASS_VERSION = "v3.0-RAILWAY"
