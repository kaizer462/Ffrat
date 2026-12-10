import json
import os
import time
import urllib.parse
import urllib.request
from flask import Flask, jsonify, request

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_USER_ID = str(os.environ.get("ADMIN_USER_ID", "7995013116"))
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
SERVER_URL = os.environ.get("SERVER_URL", "https://ffrat-1.onrender.com")

KEYS_DB = {}
USERS_DB = {}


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

    if chat_id and from_id == ADMIN_USER_ID:
        if text.startswith("/genkey"):
            new_key = f"REX-{int(time.time()) % 100000000}"
            KEYS_DB[new_key] = time.time() + 7200
            send_telegram(chat_id, f"Key generated: {new_key} (valid 2h)")
        elif text.startswith("/expire"):
            parts = text.split(maxsplit=1)
            if len(parts) == 2 and parts[1].strip() in KEYS_DB:
                KEYS_DB[parts[1].strip()] = time.time() - 1
                send_telegram(chat_id, f"Expired: {parts[1].strip()}")
            else:
                send_telegram(chat_id, "Usage: /expire <KEY>")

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
        if ADMIN_USER_ID:
            send_telegram(
                ADMIN_USER_ID,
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
                                 
