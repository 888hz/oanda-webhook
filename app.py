from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

OANDA_API_KEY = os.environ.get("OANDA_API_KEY")
OANDA_ACCOUNT_ID = os.environ.get("OANDA_ACCOUNT_ID")
OANDA_URL = "https://api-fxtrade.oanda.com/v3"

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    action = data.get("action")
    symbol = data.get("symbol")
    units = int(data.get("units", 1000))

    if action == "sell":
        units = -units

    order = {
        "order": {
            "units": str(units),
            "instrument": symbol,
            "timeInForce": "FOK",
            "type": "MARKET",
            "positionFill": "DEFAULT"
        }
    }

    headers = {
        "Authorization": f"Bearer {OANDA_API_KEY}",
        "Content-Type": "application/json"
    }

    r = requests.post(
        f"{OANDA_URL}/accounts/{OANDA_ACCOUNT_ID}/orders",
        json=order,
        headers=headers
    )

    return jsonify(r.json()), r.status_code

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
