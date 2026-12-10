import json
import os
import random
import re
import secrets
import time
import urllib.parse
import urllib.request
from flask import Flask, jsonify, request

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "9018692903:AAGukhWVLMvD3wg-1FDstBdi1b2aYnARjcI")
ADMIN_USER_ID = int(os.environ.get("ADMIN_USER_ID", "7995013116") or "7995013116")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.environ.get(
    "GOOGLE_REDIRECT_URI",
    "https://ffrat-1.onrender.com/oauth2callback",
)

KEYS_FILE = "keys_store.json"
USERS_FILE = "users_store.json"


def load_json(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_json(path: str, data: dict):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def send_tg_message(chat_id: int, text: str):
    if not BOT_TOKEN or not chat_id:
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    req
    
