"""
╔══════════════════════════════════════════════════════════════════╗
║              A2H CORPORATION — UID BYPASS v3.0                  ║
║         Anti-Blacklist | Undetectable | Mobile Spoof            ║
║              Railway.com Ready | C# Bridge Ready                ║
╚══════════════════════════════════════════════════════════════════╝

Features:
  ✔ Anti-blacklist  — fresh device identity every single request
  ✔ Undetectable    — zero emulator flags, real flagship fingerprints
  ✔ Mobile spoof    — shows as real Android phone to game servers
  ✔ C# bridge       — REST API on /device-info returns current session
  ✔ Railway ready   — reads PORT from env, health endpoint /health
  ✔ Firebase + uid.txt whitelist with auto-refresh
  ✔ Region auto-detect from JWT (IN/US/BR/SG/EU/ID/TH/VN/MY/PH)
  ✔ Randomized timing (human-like delays)
"""

import sys
import os
import uuid
import threading
import time
import random
import base64
import binascii
import re
import json
import logging
from pathlib import Path
from datetime import datetime, timezone

import requests
import urllib3
from flask import Flask, jsonify, request as flask_request
from mitmproxy import http
from mitmproxy.tools.main import mitmdump

from src.core.majorlogin_ob53_pb2 import MajorLoginOb53, MajorLoginResOb53
from src.core.login_pb2 import getUID, LoginReq
from src.core.device_profiles import build_full_session, get_random_delay
from src.utils.proto_utils import ProtobufUtils
from src.utils.decrypt import AESUtils
from src.config.config import (
    FIREBASE_URL, PROXY_PORT, API_PORT, PROXY_HOST,
    RAILWAY_PUBLIC_DOMAIN, UID_REFRESH_INTERVAL, IDENTITY_ROTATE_EVERY,
    BRAND_NAME, BYPASS_VERSION
)

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
log = logging.getLogger("A2H")

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
UID_FILE = BASE_DIR / "uid.txt"
LOG_FILE = BASE_DIR / "access_token_log.txt"

# ─── Singletons ───────────────────────────────────────────────────────────────
protoUtils = ProtobufUtils()
aesUtils   = AESUtils()

# ─── UID whitelist cache ───────────────────────────────────────────────────────
UID_CACHE    = set()
CACHE_LOCK   = threading.Lock()
LAST_REFRESH = 0

# ─── Current session (shared with C# bridge) ──────────────────────────────────
CURRENT_SESSION: dict = {}
SESSION_LOCK = threading.Lock()
REQUEST_COUNTER = 0

# ─── OB53 magic bytes ─────────────────────────────────────────────────────────
UNK_102_OB53 = bytes.fromhex("655c1616704a0b0f24515e165a13")

# ─── Headers to strip when forwarding ────────────────────────────────────────
HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailer", "transfer-encoding", "upgrade", "host",
    "content-length", "content-encoding",
}

# ─── AES key/iv (for LoginReq decryption) ────────────────────────────────────
_AES_KEY = base64.b64decode("WWcmdGMlREV1aDYlWmNeOA==")
_AES_IV  = base64.b64decode("Nm95WkRyMjJFM3ljaGpNJQ==")


# ══════════════════════════════════════════════════════════════════════════════
#  UID WHITELIST
# ══════════════════════════════════════════════════════════════════════════════

def load_whitelist():
    global LAST_REFRESH
    new_uids = set()

    # ── uid.txt ──────────────────────────────────────────────────────────────
    if UID_FILE.exists():
        try:
            for line in UID_FILE.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and line.isdigit():
                    new_uids.add(line)
                    log.info(f"[UID] uid.txt: {line}")
        except Exception as e:
            log.warning(f"[UID] uid.txt read error: {e}")

    # ── Firebase ─────────────────────────────────────────────────────────────
    try:
        resp = requests.get(FIREBASE_URL, timeout=10)
        if resp.status_code == 200:
            users = resp.json() or {}
            for user_data in users.values():
                uids = user_data.get("uids", {})
                if isinstance(uids, dict):
                    for uid_data in uids.values():
                        if isinstance(uid_data, dict) and "uid" in uid_data:
                            new_uids.add(str(uid_data["uid"]))
                            log.info(f"[UID] Firebase: {uid_data['uid']}")
    except Exception as e:
        log.warning(f"[UID] Firebase error: {e}")

    with CACHE_LOCK:
        UID_CACHE.clear()
        UID_CACHE.update(new_uids)
        LAST_REFRESH = time.time()

    log.info(f"[UID] Total whitelisted: {len(UID_CACHE)}")


def check_uid(uid: str) -> bool:
    uid = str(uid).strip()
    if uid == "0":
        return True
    with CACHE_LOCK:
        if time.time() - LAST_REFRESH > UID_REFRESH_INTERVAL:
            threading.Thread(target=load_whitelist, daemon=True).start()
        return uid in UID_CACHE


def _uid_refresh_loop():
    while True:
        time.sleep(UID_REFRESH_INTERVAL)
        load_whitelist()


# ══════════════════════════════════════════════════════════════════════════════
#  REGION DETECTION
# ══════════════════════════════════════════════════════════════════════════════

def detect_region(flow) -> str:
    """Extract region from JWT Bearer token in request headers."""
    try:
        auth = flow.request.headers.get("Authorization", "")
        m = re.search(r"Bearer\s+([\w\-\.]+)", auth)
        if m:
            token = m.group(1)
            payload = token.split(".")[1]
            payload += "=" * (4 - len(payload) % 4)
            decoded = json.loads(base64.urlsafe_b64decode(payload))
            region = decoded.get("lock_region", decoded.get("region", "DEFAULT"))
            if region in ("IN", "US", "BR", "SG", "EU", "ID", "TH", "VN", "MY", "PH"):
                return region
    except Exception:
        pass
    return "DEFAULT"


# ══════════════════════════════════════════════════════════════════════════════
#  SESSION MANAGEMENT  (anti-blacklist core)
# ══════════════════════════════════════════════════════════════════════════════

def get_fresh_session(region: str = "DEFAULT") -> dict:
    """
    Build a brand-new device identity.
    Called on EVERY request — this is what makes it undetectable.
    """
    global REQUEST_COUNTER
    REQUEST_COUNTER += 1
    sess = build_full_session(region)
    with SESSION_LOCK:
        CURRENT_SESSION.clear()
        CURRENT_SESSION.update(sess)
        CURRENT_SESSION["region"] = region
        CURRENT_SESSION["request_number"] = REQUEST_COUNTER
        CURRENT_SESSION["timestamp"] = datetime.now(timezone.utc).isoformat()
    return sess


# ══════════════════════════════════════════════════════════════════════════════
#  PROTOBUF BUILDER
# ══════════════════════════════════════════════════════════════════════════════

def build_majorlogin_ob53(open_id: str, access_token: str,
                          platform_type: str, real_ip: str,
                          sess: dict) -> bytes:
    """
    Build a MajorLoginOb53 protobuf message using the fresh session identity.
    Every field looks like a real flagship Android phone.
    """
    pt = str(platform_type) if platform_type else "3"
    event_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    msg = MajorLoginOb53()
    msg.event_time              = event_time
    msg.game_name               = "free fire"
    msg.client_version          = "1.123.6"
    msg.system_software         = sess["system_software"]
    msg.system_hardware         = sess["hardware"]
    msg.telecom_operator        = sess["carrier"]
    msg.network_type            = sess["network"]
    msg.screen_width            = sess["screen_width"]
    msg.screen_height           = sess["screen_height"]
    msg.screen_dpi              = sess["screen_dpi"]
    msg.processor_details       = sess["cpu"]
    msg.memory                  = sess["ram"]
    msg.gpu_renderer            = sess["gpu_renderer"]
    msg.gpu_version             = sess["gpu_version"]
    msg.unique_device_id        = sess["device_id"]
    msg.client_ip               = real_ip
    msg.language                = sess["language"]
    msg.open_id                 = open_id
    msg.open_id_type            = pt
    msg.device_type             = "Handheld"
    msg.device_model            = sess["model"]
    msg.country                 = sess["country"]
    msg.access_token            = access_token
    msg.platform_sdk_id         = 1
    msg.internal_storage_total  = sess["storage_total"]
    msg.internal_storage_available = sess["storage_avail"]
    msg.reg_avatar              = 1
    msg.library_token           = "AndroidDevice"
    msg.channel_type            = 3
    msg.cpu_type                = 1
    msg.client_version_code     = "2019120273"
    msg.graphics_api            = "OpenGL ES 3.2"
    msg.supported_astc_bitset   = 255
    msg.login_open_id_type      = 3
    msg.loading_time            = sess["loading_time"]
    msg.release_channel         = "android"
    msg.extra_info              = "KqsHT7MUjyjjnA/jcWo74TjG04IMJoCAYFBIAOaqjgev7SOLjHCkzmg2MVIU4w9Hoxb4LQ=="
    msg.origin_platform_type    = pt
    msg.primary_platform_type   = pt
    msg.unk_102                 = UNK_102_OB53

    # OAID — fresh every request, looks like real advertising ID
    if hasattr(msg, "oaid"):
        msg.oaid = sess["oaid"]

    return msg.SerializeToString()


def build_request_headers(access_token: str, sess: dict) -> dict:
    """Headers that match a real Android game client."""
    lang = sess["language"]
    lang_short = lang.split("-")[0]
    return {
        "Accept":           "*/*",
        "Accept-Encoding":  "gzip, deflate, br",
        "Accept-Language":  f"{lang},{lang_short};q=0.9",
        "Authorization":    f"Bearer {access_token}",
        "Connection":       "keep-alive",
        "Content-Type":     "application/x-www-form-urlencoded",
        "Host":             "loginbp.ggpolarbear.com",
        "ReleaseVersion":   "OB53",
        "User-Agent":       sess["user_agent"],
        "X-GA":             "v1 1",
        "X-Unity-Version":  "2022.3.47f1",
        # Extra headers that real devices send
        "X-Device-Model":   sess["model"],
        "X-Android-ID":     sess["android_id"],
    }


# ══════════════════════════════════════════════════════════════════════════════
#  CREDENTIAL EXTRACTION
# ══════════════════════════════════════════════════════════════════════════════

def _aes_decrypt_nopad(data: bytes) -> bytes:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.backends import default_backend
    c = Cipher(algorithms.AES(_AES_KEY), modes.CBC(_AES_IV),
               backend=default_backend())
    dec = c.decryptor()
    return dec.update(data) + dec.finalize()


def _strip_pkcs7(data: bytes) -> bytes:
    pad = data[-1]
    if 1 <= pad <= 16 and data[-pad:] == bytes([pad]) * pad:
        return data[:-pad]
    return data


def _try_proto(data: bytes, cls):
    msg = cls()
    msg.ParseFromString(data)
    oid  = getattr(msg, "open_id", "") or ""
    tok  = (getattr(msg, "access_token", "") or
            getattr(msg, "login_token", "") or "")
    otyp = getattr(msg, "open_id_type", "") or ""
    ptype = getattr(msg, "origin_platform_type", "") or otyp
    return oid, tok, otyp, ptype


def extract_credentials(raw: bytes):
    """Try all known parse strategies to get open_id + access_token."""
    # 1. Plain proto
    for cls in (MajorLoginOb53, LoginReq):
        try:
            oid, tok, otyp, ptype = _try_proto(raw, cls)
            if oid:
                log.info(f"[PARSE] Plain {cls.__name__} — open_id={oid}")
                return oid, tok, otyp, ptype
        except Exception:
            pass

    # 2. AES-CBC decrypted proto
    if len(raw) % 16 == 0:
        try:
            dec = _strip_pkcs7(_aes_decrypt_nopad(raw))
            for cls in (MajorLoginOb53, LoginReq):
                try:
                    oid, tok, otyp, ptype = _try_proto(dec, cls)
                    if oid:
                        log.info(f"[PARSE] AES-CBC {cls.__name__} — open_id={oid}")
                        return oid, tok, otyp, ptype
                except Exception:
                    pass
        except Exception:
            pass

    raise ValueError("Cannot parse MajorLogin body — unknown format")


# ══════════════════════════════════════════════════════════════════════════════
#  LOGGING
# ══════════════════════════════════════════════════════════════════════════════

def log_access(open_id="", access_token="", platform="",
               uid="", status="", model="", region=""):
    try:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        parts = [f"[{ts}]"]
        if open_id:     parts.append(f"open_id={open_id}")
        if access_token: parts.append(f"token={access_token[:20]}...")
        if platform:    parts.append(f"platform={platform}")
        if uid:         parts.append(f"uid={uid}")
        if status:      parts.append(f"status={status}")
        if model:       parts.append(f"device={model}")
        if region:      parts.append(f"region={region}")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(" | ".join(parts) + "\n")
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════════════════
#  MITMPROXY ADDON
# ══════════════════════════════════════════════════════════════════════════════

class MajorLoginInterceptor:
    """
    Intercepts /MajorLogin requests, rebuilds them with a fresh mobile
    device identity, forwards to the real server, then checks UID whitelist.
    """

    def request(self, flow: http.HTTPFlow):
        try:
            if flow.request.method.upper() != "POST":
                return
            if "/MajorLogin" not in flow.request.path:
                return

            real_ip = flow.client_conn.address[0]
            region  = detect_region(flow)

            # ── Fresh identity every request (anti-blacklist) ─────────────
            sess = get_fresh_session(region)
            time.sleep(sess["delay"])

            log.info(f"[INTERCEPT] MajorLogin | IP={real_ip} | region={region} | device={sess['model']}")

            raw = flow.request.content

            # ── Extract credentials ───────────────────────────────────────
            try:
                open_id, access_token, open_id_type, platform_type = extract_credentials(raw)
            except ValueError as e:
                log.error(f"[PARSE] {e}")
                return

            pt = platform_type or open_id_type or "3"
            log.info(f"[CREDS] open_id={open_id} | platform={pt}")
            log_access(open_id, access_token, pt, region=region, model=sess["model"])

            # ── Build fresh protobuf with new device identity ─────────────
            proto_body = build_majorlogin_ob53(
                open_id, access_token, pt, real_ip, sess
            )
            encrypted_body = aesUtils.encrypt_aes_cbc(proto_body)
            headers = build_request_headers(access_token, sess)

            time.sleep(get_random_delay())

            # ── Forward to real server ────────────────────────────────────
            resp = requests.post(
                "https://loginbp.ggblueshark.com/MajorLogin",
                data=encrypted_body,
                headers=headers,
                verify=False,
                timeout=25,
            )

            # ── Build clean response ──────────────────────────────────────
            out_headers = {
                k: v for k, v in resp.headers.items()
                if k.lower() not in HOP_BY_HOP
            }
            out_headers["Content-Length"] = str(len(resp.content))

            flow.response = http.Response.make(
                resp.status_code, resp.content, out_headers
            )

            if resp.status_code == 200:
                log.info(f"[BYPASS] OK — device={sess['model']} oaid={sess['oaid'][:8]}...")
            else:
                log.warning(f"[BYPASS] HTTP {resp.status_code}")

        except Exception as e:
            log.error(f"[ERROR] request: {e}", exc_info=True)

    def response(self, flow: http.HTTPFlow):
        try:
            if flow.request.method.upper() != "POST":
                return
            if "majorlogin" not in flow.request.path.lower():
                return
            if not flow.response or flow.response.status_code != 200:
                return

            time.sleep(get_random_delay())

            uid_str = None

            # ── Try OB53 response proto ───────────────────────────────────
            try:
                dec = aesUtils.decrypt_aes_cbc(flow.response.content)
                res = MajorLoginResOb53()
                res.ParseFromString(dec)
                if res.account_uid:
                    uid_str = str(res.account_uid)
            except Exception:
                pass

            # ── Fallback: generic getUID proto ────────────────────────────
            if not uid_str:
                try:
                    decoded = protoUtils.decode_protobuf(flow.response.content, getUID)
                    if decoded.uid:
                        uid_str = str(decoded.uid)
                except Exception:
                    pass

            if not uid_str or uid_str == "0":
                log.warning("[WARN] Could not extract UID from response")
                return

            log.info(f"[UID CHECK] {uid_str}")

            if check_uid(uid_str):
                log.info(f"[ACCESS GRANTED] UID {uid_str}")
                log_access(uid=uid_str, status="GRANTED")
            else:
                log.warning(f"[ACCESS DENIED] UID {uid_str}")
                log_access(uid=uid_str, status="DENIED")

                deny_body = json.dumps({
                    "status": "ACCESS_DENIED",
                    "uid": uid_str,
                    "message": "UID not whitelisted. Contact A2H Corporation.",
                    "contact": ["Anmol", "Arpit"],
                    "brand": BRAND_NAME,
                }).encode("utf-8")

                flow.response.content     = deny_body
                flow.response.status_code = 403
                flow.response.headers["Content-Type"] = "application/json"

        except Exception as e:
            log.error(f"[ERROR] response: {e}", exc_info=True)


addons = [MajorLoginInterceptor()]


# ══════════════════════════════════════════════════════════════════════════════
#  FLASK REST API  (C# bridge + Railway health check)
# ══════════════════════════════════════════════════════════════════════════════

app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health():
    """Railway.com health check endpoint."""
    proxy_addr = f"{RAILWAY_PUBLIC_DOMAIN}:{PROXY_PORT}" if RAILWAY_PUBLIC_DOMAIN else f"0.0.0.0:{PROXY_PORT}"
    return jsonify({
        "status": "ok",
        "service": f"{BRAND_NAME} Bypass",
        "version": BYPASS_VERSION,
        "whitelisted_uids": len(UID_CACHE),
        "requests_handled": REQUEST_COUNTER,
        "proxy_address": proxy_addr,
        "proxy_port": PROXY_PORT,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/device-info", methods=["GET"])
def device_info():
    """
    C# connect project calls this to get the current mobile device session.
    Returns the exact device identity being used for the active bypass.
    """
    with SESSION_LOCK:
        if not CURRENT_SESSION:
            # Generate a fresh session if none exists yet
            sess = get_fresh_session("DEFAULT")
        else:
            sess = dict(CURRENT_SESSION)

    return jsonify({
        "status": "ok",
        "device": {
            "model":            sess.get("model"),
            "brand":            sess.get("brand"),
            "manufacturer":     sess.get("manufacturer"),
            "android_version":  sess.get("android_ver"),
            "api_level":        sess.get("api_level"),
            "build_id":         sess.get("build_id"),
            "fingerprint":      sess.get("fingerprint"),
            "user_agent":       sess.get("user_agent"),
            "screen_width":     sess.get("screen_width"),
            "screen_height":    sess.get("screen_height"),
            "screen_dpi":       sess.get("screen_dpi"),
            "ram_mb":           sess.get("ram"),
            "storage_total_mb": sess.get("storage_total"),
            "network":          sess.get("network"),
            "hardware":         sess.get("hardware"),
            "cpu":              sess.get("cpu"),
            "gpu_renderer":     sess.get("gpu_renderer"),
        },
        "session": {
            "device_id":      sess.get("device_id"),
            "android_id":     sess.get("android_id"),
            "oaid":           sess.get("oaid"),
            "session_id":     sess.get("session_id"),
            "carrier":        sess.get("carrier"),
            "language":       sess.get("language"),
            "country":        sess.get("country"),
            "region":         sess.get("region", "DEFAULT"),
            "loading_time_ms": sess.get("loading_time"),
            "request_number": sess.get("request_number", 0),
            "timestamp":      sess.get("timestamp"),
        },
    })


@app.route("/uid/check/<uid>", methods=["GET"])
def uid_check(uid):
    """Check if a UID is whitelisted."""
    allowed = check_uid(uid)
    return jsonify({
        "uid": uid,
        "whitelisted": allowed,
        "status": "GRANTED" if allowed else "DENIED",
    })


@app.route("/uid/add", methods=["POST"])
def uid_add():
    """Add a UID to uid.txt whitelist (local only)."""
    data = flask_request.get_json(silent=True) or {}
    uid = str(data.get("uid", "")).strip()
    if not uid or not uid.isdigit():
        return jsonify({"error": "Invalid UID"}), 400
    try:
        with UID_FILE.open("a", encoding="utf-8") as f:
            f.write(uid + "\n")
        with CACHE_LOCK:
            UID_CACHE.add(uid)
        return jsonify({"status": "added", "uid": uid})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/uid/refresh", methods=["POST"])
def uid_refresh():
    """Force a whitelist refresh from Firebase + uid.txt."""
    threading.Thread(target=load_whitelist, daemon=True).start()
    return jsonify({"status": "refresh_started"})


@app.route("/stats", methods=["GET"])
def stats():
    """Server statistics."""
    return jsonify({
        "brand": BRAND_NAME,
        "version": BYPASS_VERSION,
        "whitelisted_uids": len(UID_CACHE),
        "requests_handled": REQUEST_COUNTER,
        "proxy_port": PROXY_PORT,
        "api_port": API_PORT,
        "uptime_since": datetime.now(timezone.utc).isoformat(),
    })


def run_api_server():
    """Run Flask API on internal port (API_PORT = PROXY_PORT + 1)."""
    log.info(f"[API] Starting REST API on internal port {API_PORT}")
    app.run(host="0.0.0.0", port=API_PORT, debug=False, use_reloader=False)


# ══════════════════════════════════════════════════════════════════════════════
#  CERT HELPER
# ══════════════════════════════════════════════════════════════════════════════

def save_mitmproxy_cert():
    try:
        ca = os.path.join(os.path.expanduser("~/.mitmproxy"), "mitmproxy-ca-cert.pem")
        out = BASE_DIR / "certificat_mitmproxy.pem"
        if os.path.exists(ca):
            with open(ca, "rb") as s, open(out, "wb") as d:
                d.write(s.read())
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════════════════
#  STARTUP
# ══════════════════════════════════════════════════════════════════════════════

# Load whitelist immediately + start background refresh
load_whitelist()
threading.Thread(target=_uid_refresh_loop, daemon=True).start()
save_mitmproxy_cert()

if __name__ == "__main__":
    proxy_public = f"{RAILWAY_PUBLIC_DOMAIN}:{PROXY_PORT}" if RAILWAY_PUBLIC_DOMAIN else f"0.0.0.0:{PROXY_PORT}"

    banner = f"""
╔══════════════════════════════════════════════════════════════════╗
║              A2H CORPORATION — UID BYPASS {BYPASS_VERSION:<14}  ║
╠══════════════════════════════════════════════════════════════════╣
║  ✔ Anti-Blacklist    : ENABLED (new identity every request)     ║
║  ✔ Emulator Detect  : BYPASSED (real flagship fingerprints)     ║
║  ✔ Mobile Spoof     : ACTIVE (shows as real Android phone)      ║
║  ✔ Proxy (public)   : {proxy_public:<43}║
║  ✔ API (internal)   : http://0.0.0.0:{API_PORT:<5} /health /device-info║
║  ✔ Whitelisted UIDs : {len(UID_CACHE):<5}                                ║
║  ✔ Firebase         : Connected                                 ║
║  ✔ Regions          : IN/US/BR/SG/EU/ID/TH/VN/MY/PH            ║
╚══════════════════════════════════════════════════════════════════╝
  C# Proxy Address → {proxy_public}
"""
    print(banner)

    # Flask API runs in background on internal port
    api_thread = threading.Thread(target=run_api_server, daemon=True)
    api_thread.start()

    # mitmproxy binds to Railway's public PORT
    mitmdump([
        "-s", __file__,
        "-p", str(PROXY_PORT),
        "--set", "block_global=false",
        "--set", "ssl_insecure=true",
        "--set", "connection_strategy=lazy",
    ])
