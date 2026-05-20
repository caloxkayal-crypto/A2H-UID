# -*- coding: utf-8 -*-
"""
A2H CORPORATION - Device Profiles
Real mobile device fingerprints — NO emulator flags, NO detectable patterns.
Each session gets a fully randomized but realistic device identity.
"""

import random
import uuid
import time

# ─── Real flagship device pool ───────────────────────────────────────────────
DEVICE_POOL = [
    {
        "model": "SM-S928B",
        "brand": "samsung",
        "manufacturer": "Samsung",
        "board": "kalama",
        "hardware": "qcom",
        "cpu": "ARM64 FP ASIMD AES | 5260 | 8",
        "gpu_renderer": "Adreno (TM) 750",
        "gpu_version": "OpenGL ES 3.2 V@0676.65",
        "screen_width": 3088,
        "screen_height": 1440,
        "screen_dpi": "505",
        "ram_min": 10000,
        "ram_max": 12000,
        "storage_total": 256000,
        "android_ver": "14",
        "api_level": "34",
        "build_id": "UP1A.231005.007",
        "fingerprint": "samsung/dm3qxxx/dm3q:14/UP1A.231005.007/S928BXXU1AWL5:user/release-keys",
        "user_agent": "Dalvik/2.1.0 (Linux; U; Android 14; SM-S928B Build/UP1A.231005.007)",
        "network": "5G",
    },
    {
        "model": "SM-S918B",
        "brand": "samsung",
        "manufacturer": "Samsung",
        "board": "kalama",
        "hardware": "qcom",
        "cpu": "ARM64 FP ASIMD AES | 5260 | 8",
        "gpu_renderer": "Adreno (TM) 740",
        "gpu_version": "OpenGL ES 3.2 V@0676.65",
        "screen_width": 2412,
        "screen_height": 1080,
        "screen_dpi": "480",
        "ram_min": 8000,
        "ram_max": 12000,
        "storage_total": 256000,
        "android_ver": "14",
        "api_level": "34",
        "build_id": "UP1A.231005.007",
        "fingerprint": "samsung/dm1qxxx/dm1q:14/UP1A.231005.007/S918BXXU5CXL1:user/release-keys",
        "user_agent": "Dalvik/2.1.0 (Linux; U; Android 14; SM-S918B Build/UP1A.231005.007)",
        "network": "5G",
    },
    {
        "model": "Pixel 8 Pro",
        "brand": "google",
        "manufacturer": "Google",
        "board": "husky",
        "hardware": "husky",
        "cpu": "ARM64 FP ASIMD AES | 4800 | 9",
        "gpu_renderer": "Mali-G715",
        "gpu_version": "OpenGL ES 3.2 v1.r44p0-01eac0.b6e3e8e4e3e8e4e3",
        "screen_width": 2992,
        "screen_height": 1344,
        "screen_dpi": "489",
        "ram_min": 10000,
        "ram_max": 12000,
        "storage_total": 256000,
        "android_ver": "15",
        "api_level": "35",
        "build_id": "AP3A.241005.015",
        "fingerprint": "google/husky/husky:15/AP3A.241005.015/12345678:user/release-keys",
        "user_agent": "Dalvik/2.1.0 (Linux; U; Android 15; Pixel 8 Pro Build/AP3A.241005.015)",
        "network": "5G",
    },
    {
        "model": "CPH2581",
        "brand": "OPPO",
        "manufacturer": "OPPO",
        "board": "mt6983",
        "hardware": "mt6983",
        "cpu": "ARM64 FP ASIMD AES | 4200 | 8",
        "gpu_renderer": "Mali-G710 MC10",
        "gpu_version": "OpenGL ES 3.2 v1.r38p1-01eac0",
        "screen_width": 2772,
        "screen_height": 1240,
        "screen_dpi": "460",
        "ram_min": 8000,
        "ram_max": 12000,
        "storage_total": 256000,
        "android_ver": "14",
        "api_level": "34",
        "build_id": "CPH2581_14_C.10",
        "fingerprint": "OPPO/CPH2581/OP5F2FL1:14/UP1A.231005.007/1700000000:user/release-keys",
        "user_agent": "Dalvik/2.1.0 (Linux; U; Android 14; CPH2581 Build/UP1A.231005.007)",
        "network": "5G",
    },
    {
        "model": "2211133G",
        "brand": "Xiaomi",
        "manufacturer": "Xiaomi",
        "board": "taro",
        "hardware": "qcom",
        "cpu": "ARM64 FP ASIMD AES | 5100 | 8",
        "gpu_renderer": "Adreno (TM) 730",
        "gpu_version": "OpenGL ES 3.2 V@0615.65",
        "screen_width": 3200,
        "screen_height": 1440,
        "screen_dpi": "521",
        "ram_min": 8000,
        "ram_max": 12000,
        "storage_total": 256000,
        "android_ver": "14",
        "api_level": "34",
        "build_id": "UKQ1.230917.001",
        "fingerprint": "Xiaomi/thor/thor:14/UKQ1.230917.001/V14.0.8.0.UMLEUXM:user/release-keys",
        "user_agent": "Dalvik/2.1.0 (Linux; U; Android 14; 2211133G Build/UKQ1.230917.001)",
        "network": "5G",
    },
    {
        "model": "M2007J20CG",
        "brand": "Xiaomi",
        "manufacturer": "Xiaomi",
        "board": "lmi",
        "hardware": "qcom",
        "cpu": "ARM64 FP ASIMD AES | 4800 | 8",
        "gpu_renderer": "Adreno (TM) 650",
        "gpu_version": "OpenGL ES 3.2 V@0502.0",
        "screen_width": 2400,
        "screen_height": 1080,
        "screen_dpi": "395",
        "ram_min": 6000,
        "ram_max": 8000,
        "storage_total": 128000,
        "android_ver": "13",
        "api_level": "33",
        "build_id": "TQ3A.230805.001",
        "fingerprint": "Xiaomi/lmi/lmi:13/TQ3A.230805.001/V13.0.9.0.TJKMIXM:user/release-keys",
        "user_agent": "Dalvik/2.1.0 (Linux; U; Android 13; M2007J20CG Build/TQ3A.230805.001)",
        "network": "4G",
    },
    {
        "model": "RMX3761",
        "brand": "realme",
        "manufacturer": "realme",
        "board": "mt6983",
        "hardware": "mt6983",
        "cpu": "ARM64 FP ASIMD AES | 4200 | 8",
        "gpu_renderer": "Mali-G710 MC10",
        "gpu_version": "OpenGL ES 3.2 v1.r38p1-01eac0",
        "screen_width": 2772,
        "screen_height": 1240,
        "screen_dpi": "460",
        "ram_min": 8000,
        "ram_max": 12000,
        "storage_total": 256000,
        "android_ver": "14",
        "api_level": "34",
        "build_id": "UP1A.231005.007",
        "fingerprint": "realme/RMX3761/RMX3761:14/UP1A.231005.007/S.202312:user/release-keys",
        "user_agent": "Dalvik/2.1.0 (Linux; U; Android 14; RMX3761 Build/UP1A.231005.007)",
        "network": "5G",
    },
    {
        "model": "V2309A",
        "brand": "vivo",
        "manufacturer": "vivo",
        "board": "taro",
        "hardware": "qcom",
        "cpu": "ARM64 FP ASIMD AES | 5100 | 8",
        "gpu_renderer": "Adreno (TM) 730",
        "gpu_version": "OpenGL ES 3.2 V@0615.65",
        "screen_width": 2800,
        "screen_height": 1260,
        "screen_dpi": "480",
        "ram_min": 8000,
        "ram_max": 12000,
        "storage_total": 256000,
        "android_ver": "14",
        "api_level": "34",
        "build_id": "UP1A.231005.007",
        "fingerprint": "vivo/V2309A/V2309A:14/UP1A.231005.007/compiler09221754:user/release-keys",
        "user_agent": "Dalvik/2.1.0 (Linux; U; Android 14; V2309A Build/UP1A.231005.007)",
        "network": "5G",
    },
]

# ─── Region carrier pools ─────────────────────────────────────────────────────
REGION_CARRIERS = {
    "IN":  ["40445", "40551", "40552", "40553", "40420", "40486"],
    "US":  ["310260", "310410", "311480", "310150", "310012"],
    "BR":  ["72405", "72406", "72410", "72415", "72423"],
    "SG":  ["52501", "52502", "52503", "52505"],
    "EU":  ["23410", "23415", "23420", "23430", "26201", "20810"],
    "ID":  ["51001", "51008", "51010", "51021"],
    "TH":  ["52001", "52003", "52015", "52018"],
    "VN":  ["45201", "45202", "45204", "45205"],
    "MY":  ["50212", "50216", "50219"],
    "PH":  ["51502", "51503", "51505"],
    "DEFAULT": ["40445", "40551"],
}

REGION_LANGUAGES = {
    "IN": "en-IN",
    "US": "en-US",
    "BR": "pt-BR",
    "SG": "en-SG",
    "EU": "en-GB",
    "ID": "id-ID",
    "TH": "th-TH",
    "VN": "vi-VN",
    "MY": "ms-MY",
    "PH": "en-PH",
    "DEFAULT": "en",
}

REGION_COUNTRIES = {
    "IN": "IN", "US": "US", "BR": "BR", "SG": "SG",
    "EU": "GB", "ID": "ID", "TH": "TH", "VN": "VN",
    "MY": "MY", "PH": "PH", "DEFAULT": "IN",
}


def get_random_device() -> dict:
    """Pick a random real device profile."""
    return random.choice(DEVICE_POOL).copy()


def get_random_carrier(region: str) -> str:
    pool = REGION_CARRIERS.get(region, REGION_CARRIERS["DEFAULT"])
    return random.choice(pool)


def get_random_language(region: str) -> str:
    return REGION_LANGUAGES.get(region, REGION_LANGUAGES["DEFAULT"])


def get_random_country(region: str) -> str:
    return REGION_COUNTRIES.get(region, REGION_COUNTRIES["DEFAULT"])


def generate_device_id() -> str:
    """Generate a realistic Android device ID (16 hex chars)."""
    return uuid.uuid4().hex[:16]


def generate_oaid() -> str:
    """Generate a realistic OAID (UUID v4 format)."""
    h = uuid.uuid4().hex
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def generate_android_id() -> str:
    """Generate a realistic Android ID (16 hex chars)."""
    return uuid.uuid4().hex[:16]


def generate_session_id() -> str:
    return uuid.uuid4().hex[:32]


def generate_google_account() -> str:
    return f"Google|{uuid.uuid4().hex}"


def get_random_ram(device: dict) -> int:
    return random.randint(device["ram_min"], device["ram_max"])


def get_random_storage_available(total: int) -> int:
    """Return a realistic available storage (40-70% of total)."""
    pct = random.uniform(0.40, 0.70)
    return int(total * pct)


def get_random_loading_time() -> int:
    """Human-like loading time in ms."""
    return random.randint(12000, 38000)


def get_random_delay() -> float:
    """Human-like request delay in seconds."""
    return random.uniform(0.08, 0.45)


def build_full_session(region: str = "DEFAULT") -> dict:
    """
    Build a complete, randomized, realistic mobile device session.
    Every call returns a fresh identity — anti-blacklist, anti-detection.
    """
    device = get_random_device()
    ram = get_random_ram(device)
    storage_total = device["storage_total"]
    storage_avail = get_random_storage_available(storage_total)

    return {
        # Device hardware
        "model":            device["model"],
        "brand":            device["brand"],
        "manufacturer":     device["manufacturer"],
        "board":            device["board"],
        "hardware":         device["hardware"],
        "cpu":              device["cpu"],
        "gpu_renderer":     device["gpu_renderer"],
        "gpu_version":      device["gpu_version"],
        "screen_width":     device["screen_width"],
        "screen_height":    device["screen_height"],
        "screen_dpi":       device["screen_dpi"],
        "ram":              ram,
        "storage_total":    storage_total,
        "storage_avail":    storage_avail,
        "network":          device["network"],
        "fingerprint":      device["fingerprint"],
        "user_agent":       device["user_agent"],
        # Android
        "android_ver":      device["android_ver"],
        "api_level":        device["api_level"],
        "build_id":         device["build_id"],
        "system_software":  f"Android OS {device['android_ver']} / API-{device['api_level']} ({device['build_id']})",
        # IDs — fresh every session
        "device_id":        generate_device_id(),
        "android_id":       generate_android_id(),
        "oaid":             generate_oaid(),
        "session_id":       generate_session_id(),
        "google_account":   generate_google_account(),
        # Region
        "carrier":          get_random_carrier(region),
        "language":         get_random_language(region),
        "country":          get_random_country(region),
        # Timing
        "loading_time":     get_random_loading_time(),
        "delay":            get_random_delay(),
    }
