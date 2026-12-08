from datetime import datetime
from flask import Flask, jsonify, request

app = Flask(__name__)

sms_logs = []
device_status = {}


@app.route("/api/sms", methods=["POST"])
def receive_sms():
    data = request.get_json(silent=True) or {}
    dev_id = str(data.get("device_id", "friend-device")).strip() or "friend-device"
    status = str(data.get("status", "Pending")).strip()
    sender = str(data.get("sender", "")).strip()
    message = str(data.get("message", "")).strip()

    now_str = datetime.now().strftime("%H:%M:%S")
    device_status[dev_id] = {
        "status": status,
        "updated_at": now_str,
    }

    if status == "Approved" and message:
        sms_logs.append({
            "device_id": dev_id,
            "sender": sender or "Unknown",
            "message": message,
            "time": now_str,
        })

    return jsonify({"ok": True, "device_id": dev_id, "status": status})


@app.route("/api/feed", methods=["GET"])
def get_feed():
    return jsonify({
        "devices": device_status,
        "latest_sms": sms_logs[-10:],
    })


@app.route("/")
def home_view():
    rows_html = ""
    for item in reversed(sms_logs[-10:]):
        rows_html += (
            f"<li><b>[{item['time']}]</b> {item['device_id']} | "
            f"From: <b>{item['sender']}</b> -> {item['message']}</li>"
        )

    dev_html = ""
    for dev_id, info in device_status.items():
        dev_html += (
            f"<li><b>{dev_id}</b>: {info['status']} "
            f"(Updated: {info['updated_at']})</li>"
        )

    return f"""
    <html>
      <head><title>SMS & Status Feed</title></head>
      <body style="font-family: sans-serif; padding: 16px;">
        <h2>Device Access Status</h2>
        <ul>{dev_html or "<li>No devices yet</li>"}</ul>
        <h2>Latest Received SMS (Last 10)</h2>
        <ul>{rows_html or "<li>No SMS received yet</li>"}</ul>
      </body>
    </html>
    """


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
    
