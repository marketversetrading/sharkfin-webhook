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


@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        body = request.get_data(as_text=True)
        try:
            payload = request.get_json(silent=True)
            message = payload.get("message") if payload else None
        except Exception:
            message = None

        alert_text = message or body or "(empty alert)"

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
