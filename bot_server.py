import json
import os
import secrets
import time
import urllib.request
from flask import Flask, jsonify, request

app = Flask(__name__)

BOT_TOKEN = "9018692903:AAGukhWVLMvD3wg-1FDstBdi1b2aYnARjcI"
ADMIN_ID = 7995013116
KEYS_FILE = "keys.json"

DURATION_MAP = {
    "1h": 1 * 3600,
    "24h": 24 * 3600,
    "7d": 7 * 24 * 3600,
}


def load_keys():
    if not os.path.exists(KEYS_FILE):
        return {}
    with open(KEYS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_keys(data):
    with open(KEYS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def send_tg_message(chat_id, text):
    if not BOT_TOKEN:
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception:
        pass


def make_key(duration="24h"):
    sec = DURATION_MAP.get(duration, 24 * 3600)
    now = int(time.time())
    expires_at = now + sec
    key = "REX-" + secrets.token_hex(4).upper()

    keys = load_keys()
    keys[key] = {}
        "duration": duration,
        "created_at": now,
        "expires_at": expires_at,
        "active": True
  
