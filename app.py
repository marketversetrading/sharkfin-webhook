import os
import logging
import requests
from flask import Flask, request, jsonify

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = "549571519"
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"


def send_telegram(message: str) -> None:
    response = requests.post(
        TELEGRAM_API_URL,
        json={"chat_id": TELEGRAM_CHAT_ID, "text": message},
        timeout=10,
    )
    response.raise_for_status()


def format_alert(payload: dict, raw_body: str) -> str:
    """Return a human-readable Telegram message from any alert payload."""
    if not payload:
        return raw_body or "(empty alert)"

    # Explicit 'message' field — use as-is
    if "message" in payload:
        return payload["message"]

    # TradingView structured payload: symbol / setup / price / time
    symbol = payload.get("symbol", "")
    setup  = payload.get("setup", "")
    price  = payload.get("price", "")
    time   = payload.get("time", "")

    if symbol or setup:
        direction = ""
        if "LONG" in setup.upper():
            direction = "📈"
        elif "SHORT" in setup.upper():
            direction = "📉"
        else:
            direction = "🦈"

        lines = [f"{direction} {setup} — {symbol}".strip(" —")]
        if price:
            lines.append(f"💰 Price: {price}")
        if time:
            lines.append(f"🕐 {time}")
        return "\n".join(lines)

    # Fallback: pretty-print whatever keys arrived
    lines = ["🦈 TradingView Alert"]
    for k, v in payload.items():
        lines.append(f"{k}: {v}")
    return "\n".join(lines)


@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    """Lightweight keep-alive endpoint. An external pinger hits this every
    ~10 min so Render's free tier never spins the service down, which is what
    caused TradingView alerts to time out on the first hit after idle."""
    return jsonify({"status": "alive"}), 200


@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        body = request.get_data(as_text=True)
        try:
            payload = request.get_json(silent=True)
        except Exception:
            payload = None

        alert_text = format_alert(payload, body)

        logger.info("Incoming TradingView alert: %s", alert_text)

        try:
            send_telegram(alert_text)
            logger.info("Forwarded to Telegram successfully")
        except Exception as exc:
            logger.error("Failed to forward to Telegram: %s", exc)

    except Exception as exc:
        logger.error("Unexpected error handling webhook: %s", exc)

    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
