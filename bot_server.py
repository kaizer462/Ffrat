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
    keys[key] = {
        "duration": duration,
        "created_at": now,
        "expires_at": expires_at,
        "active": True,
    }
    save_keys(keys)
    return key, duration, expires_at, expires_at - now


@app.post("/create-key")
def api_create_key():
    body = request.get_json(silent=True) or {}
    duration = body.get("duration", "24h")
    if duration not in DURATION_MAP:
        return jsonify({"ok": False, "error": "Use 1h, 24h, or 7d"}), 400
    key, dur, exp, rem = make_key(duration)
    return jsonify({
        "ok": True,
        "key": key,
        "duration": dur,
        "expires_at": exp,
        "remaining_sec": rem,
    })


@app.post("/verify")
def api_verify_key():
    body = request.get_json(silent=True) or {}
    key = (body.get("key") or "").strip().upper()
    if not key:
        return jsonify({"valid": False, "reason": "empty_key"}), 400

    keys = load_keys()
    record = keys.get(key)
    if not record or not record.get("active", True):
        return jsonify({"valid": False, "reason": "invalid_key"})

    now = int(time.time())
    rem = int(record["expires_at"]) - now
    if rem <= 0:
        return jsonify({"valid": False, "reason": "expired", "remaining_sec": 0})

    return jsonify({
        "valid": True,
        "key": key,
        "duration": record.get("duration"),
        "remaining_sec": rem,
    })


@app.post("/webhook")
def tg_webhook():
    update = request.get_json(silent=True) or {}
    msg = update.get("message") or {}
    text = (msg.get("text") or "").strip()
    chat_id = (msg.get("chat") or {}).get("id")
    from_id = (msg.get("from") or {}).get("id")

    if not chat_id:
        return jsonify({"ok": True})

    if ADMIN_ID and from_id != ADMIN_ID:
        send_tg_message(chat_id, "Unauthorized user.")
        return jsonify({"ok": True})

    if text.startswith("/genkey"):
        parts = text.split()
        dur = parts[1].lower() if len(parts) > 1 else "24h"
        if dur not in DURATION_MAP:
            send_tg_message(chat_id, "Usage: /genkey 1h | 24h | 7d")
            return jsonify({"ok": True})

        key, dur, _exp, rem = make_key(dur)
        send_tg_message(
            chat_id,
            f"Key Created!\nKey: {key}\nDuration: {dur}\nRemaining Sec: {rem}",
        )
    elif text == "/start":
        send_tg_message(chat_id, "Commands:\n/genkey 1h\n/genkey 24h\n/genkey 7d")

    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
    
