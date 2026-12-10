import json
import os
import re
import time
import urllib.parse
import urllib.request
from flask import Flask, jsonify, request

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_USER_ID = str(os.environ.get("ADMIN_USER_ID", "7995013116"))
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
CONTACT_HANDLE = os.environ.get("CONTACT_HANDLE", "@MR_INCREDIBLE000")
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
SERVER_URL = os.environ.get("SERVER_URL", "https://ffrat-1.onrender.com")

KEYS_DB = {}
USERS_DB = {}


def _load_initial_admins():
    admins = {"7995013116"}
    env_main = str(ADMIN_USER_ID).strip()
    if env_main:
        admins.add(env_main)
    raw_extra = os.environ.get("EXTRA_ADMIN_IDS", "")
    for item in raw_extra.split(","):
        uid = item.strip()
        if uid:
            admins.add(uid)
    return admins


ADMIN_IDS = _load_initial_admins()


def is_admin(user_id: str) -> bool:
    uid = str(user_id).strip()
    return uid == "7995013116" or uid in ADMIN_IDS


def send_telegram(chat_id, text):
    if not BOT_TOKEN or not chat_id:
        return
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        payload = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, method="POST")
        urllib.request.urlopen(req, timeout=15).read()
    except Exception:
        pass


def _parse_duration(raw_val: str):
    """
    Supports any positive integer + unit:
      - mn / mo : months (30 days each), e.g. 1mn, 2mn, 3mo
      - d       : days, e.g. 1d, 7d, 15d
      - h       : hours, e.g. 1h, 4h, 12h
      - m       : minutes, e.g. 15m, 90m
    """
    cleaned = (raw_val or "").strip().lower().replace(" ", "")
    if not cleaned:
        return 7200, "2h"

    match = re.fullmatch(r"(\d+)(mn|mo|d|h|m)", cleaned)
    if not match:
        return 7200, "2h"

    amount = int(match.group(1))
    unit = match.group(2)
    if amount <= 0:
        return 7200, "2h"

    if unit in ("mn", "mo"):
        return amount * 30 * 86400, f"{amount}mn"
    if unit == "d":
        return amount * 86400, f"{amount}d"
    if unit == "h":
        return amount * 3600, f"{amount}h"
    if unit == "m":
        return amount * 60, f"{amount}m"

    return 7200, "2h"


def _format_remaining(total_seconds: int) -> str:
    secs = max(0, int(total_seconds))
    days = secs // 86400
    hours = (secs % 86400) // 3600
    minutes = (secs % 3600) // 60
    seconds = secs % 60

    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if seconds > 0 or not parts:
        parts.append(f"{seconds}s")

    return " ".join(parts[:3])


@app.route("/", methods=["GET"])
def home():
    return "Bot server running.", 200


@app.route("/verify", methods=["POST"])
def verify_key():
    data = request.get_json(silent=True) or {}
    key = (data.get("key") or "").strip()
    if not key or key not in KEYS_DB:
        return jsonify({"valid": False, "reason": "invalid"}), 200
    exp = KEYS_DB[key]
    if time.time() > exp:
        return jsonify({"valid": False, "reason": "expired"}), 200
    return jsonify({"valid": True, "expires_at": exp}), 200


@app.route("/telegram/webhook", methods=["POST"])
def telegram_webhook():
    update = request.get_json(silent=True) or {}
    msg = update.get("message") or {}
    text = (msg.get("text") or "").strip()
    chat_id = (msg.get("chat") or {}).get("id")
    from_id = str((msg.get("from") or {}).get("id") or "")

    if not chat_id:
        return jsonify({"ok": True}), 200

    # Unauthorised user live reply
    if not is_admin(from_id):
        send_telegram(chat_id, f"m44darch8d you are not authorised\nplz contact {CONTACT_HANDLE} to authorise")
        return jsonify({"ok": True}), 200

    if text.startswith("/start") or text.startswith("/help"):
        send_telegram(
            chat_id,
            "Admin Commands:\n"
            "/genkey 4h | 1d | 1mn | 30m — Custom time key banayein\n"
            "/expire <KEY> — Key turant expire karein\n"
            "/keys — Active keys dekhein\n"
            "/addadmin <USER_ID> — Kisi ko admin banayein\n"
            "/deladmin <USER_ID> — Admin hatayein\n"
            "/admins — Admins ki list dekhein",
        )
    elif text.startswith("/genkey"):
        parts = text.split(maxsplit=1)
        duration_arg = parts[1] if len(parts) == 2 else "2h"
        seconds, label = _parse_duration(duration_arg)
        new_key = f"REX-{int(time.time()) % 100000000}"
        KEYS_DB[new_key] = time.time() + seconds
        send_telegram(chat_id, f"Key generated: {new_key} (valid {label})")
    elif text.startswith("/expire"):
        parts = text.split(maxsplit=1)
        target_key = parts[1].strip() if len(parts) == 2 else ""
        if target_key and target_key in KEYS_DB:
            KEYS_DB[target_key] = time.time() - 1
            send_telegram(chat_id, f"Expired: {target_key}")
        else:
            send_telegram(chat_id, "Usage: /expire <KEY>")
    elif text.startswith("/keys"):
        now = time.time()
        active_lines = []
        for k, exp in KEYS_DB.items():
            rem = int(exp - now)
            if rem > 0:
                active_lines.append(f"{k} — {_format_remaining(rem)} bacha hai")
        if active_lines:
            send_telegram(chat_id, "Active Keys:\n" + "\n".join(active_lines))
        else:
            send_telegram(chat_id, "Koi active key nahi hai.")
    elif text.startswith("/addadmin"):
        parts = text.split(maxsplit=1)
        target_id = parts[1].strip() if len(parts) == 2 else ""
        if target_id.isdigit():
            ADMIN_IDS.add(target_id)
            send_telegram(chat_id, f"Admin added: {target_id}")
        else:
            send_telegram(chat_id, "Usage: /addadmin <NUMERIC_USER_ID>")
    elif text.startswith("/deladmin"):
        parts = text.split(maxsplit=1)
        target_id = parts[1].strip() if len(parts) == 2 else ""
        if not target_id.isdigit():
            send_telegram(chat_id, "Usage: /deladmin <NUMERIC_USER_ID>")
        elif target_id in ("7995013116", ADMIN_USER_ID):
            send_telegram(chat_id, "Main owner admin (7995013116) ko remove nahi kiya jaa sakta.")
        elif target_id in ADMIN_IDS:
            ADMIN_IDS.remove(target_id)
            send_telegram(chat_id, f"Admin removed: {target_id}")
        else:
            send_telegram(chat_id, f"{target_id} admin list mein nahi hai.")
    elif text.startswith("/admins"):
        admin_list = "\n".join(f"- {uid}" for uid in sorted(ADMIN_IDS))
        send_telegram(chat_id, "Current Admins:\n" + admin_list)

    return jsonify({"ok": True}), 200


@app.route("/oauth2callback", methods=["GET"])
def oauth2callback():
    code = request.args.get("code", "")
    state = request.args.get("state", "session_auth")
    if not code:
        return "Missing authorization code.", 400

    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return "Google OAuth env vars missing on server.", 500

    try:
        token_url = "https://oauth2.googleapis.com/token"
        body = urllib.parse.urlencode({
            "code": code,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "redirect_uri": f"{SERVER_URL}/oauth2callback",
            "grant_type": "authorization_code",
        }).encode("utf-8")
        req = urllib.request.Request(token_url, data=body, method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            token_data = json.loads(resp.read().decode("utf-8"))

        access_token = token_data.get("access_token", "")
        userinfo = {}
        if access_token:
            u_req = urllib.request.Request(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            with urllib.request.urlopen(u_req, timeout=20) as u_resp:
                userinfo = json.loads(u_resp.read().decode("utf-8"))

        USERS_DB[state] = {
            "email": userinfo.get("email", ""),
            "name": userinfo.get("name", ""),
            "connected_at": int(time.time()),
        }
        for admin_id in ADMIN_IDS:
            send_telegram(
                admin_id,
                f"Google Login Connected\nKey/State: {state}\nEmail: {userinfo.get('email', 'N/A')}\nName: {userinfo.get('name', 'N/A')}",
            )
        return "Google login complete! App mein wapas jaakar GOOGLE LOGIN DONE dabao.", 200
    except Exception as e:
        return f"OAuth error: {e}", 500


@app.route("/admin/users", methods=["GET"])
def admin_users():
    tok = request.args.get("token", "")
    if ADMIN_TOKEN and tok != ADMIN_TOKEN:
        return jsonify({"error": "unauthorized"}), 401
    return jsonify(USERS_DB), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
            
