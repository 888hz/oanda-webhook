import os
import json
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

OANDA_API_KEY    = os.environ.get("OANDA_API_KEY")
OANDA_ACCOUNT_ID = os.environ.get("OANDA_ACCOUNT_ID")
OANDA_ENV        = os.environ.get("OANDA_ENV", "practice")

BASE_URL = "https://api-fxtrade.oanda.com" if OANDA_ENV == "live" else "https://api-fxpractice.oanda.com"

HEADERS = {
    "Authorization": f"Bearer {OANDA_API_KEY}",
    "Content-Type": "application/json"
}

@app.route("/")
def home():
    return jsonify({"status": "Apex Webhook Server Running"})

@app.route("/status")
def status():
    url = f"{BASE_URL}/v3/accounts/{OANDA_ACCOUNT_ID}/summary"
    r = requests.get(url, headers=HEADERS)
    if r.status_code == 200:
        data = r.json()
        balance = data["account"]["balance"]
        currency = data["account"]["currency"]
        return jsonify({
            "status": "connected",
            "balance": balance,
            "currency": currency,
            "environment": OANDA_ENV
        })
    return jsonify({"status": "error", "message": r.text}), 400

@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        data = request.get_json(force=True)
        print(f"Received: {data}")

        action     = data.get("action", "").lower()
        instrument = data.get("instrument", "AUD_USD").replace("/", "_")
        units      = int(data.get("units", 1000))
        sl         = data.get("sl")
        tp1        = data.get("tp1")

        if action not in ["buy", "sell", "close"]:
            return jsonify({"error": "Invalid action"}), 400

        if action == "close":
            return close_trades(instrument)

        side_units = units if action == "buy" else -units

        order = {
            "order": {
                "type": "MARKET",
                "instrument": instrument,
                "units": str(side_units),
                "timeInForce": "FOK",
                "positionFill": "DEFAULT"
            }
        }

        if sl:
            order["order"]["stopLossOnFill"] = {
                "price": str(round(float(sl), 5)),
                "timeInForce": "GTC"
            }

        if tp1:
            order["order"]["takeProfitOnFill"] = {
                "price": str(round(float(tp1), 5)),
                "timeInForce": "GTC"
            }

        url = f"{BASE_URL}/v3/accounts/{OANDA_ACCOUNT_ID}/orders"
        r = requests.post(url, headers=HEADERS, json=order)

        print(f"OANDA response: {r.status_code} {r.text}")

        if r.status_code in [200, 201]:
            return jsonify({"status": "order placed", "response": r.json()})
        return jsonify({"status": "error", "message": r.text}), 400

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"error": str(e)}), 500

def close_trades(instrument):
    url = f"{BASE_URL}/v3/accounts/{OANDA_ACCOUNT_ID}/positions/{instrument}/close"
    body = {"longUnits": "ALL", "shortUnits": "ALL"}
    r = requests.put(url, headers=HEADERS, json=body)
    return jsonify({"status": "closed", "response": r.json()})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
