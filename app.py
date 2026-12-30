import os
import json
import requests
from flask import Flask, request
import google.generativeai as genai

app = Flask(__name__)

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)

# 3.5 na cholle 2.0 dia cholbo
try:
    model = genai.GenerativeModel("gemini-3.5-flash")
    model.generate_content("hi")
except:
    model = genai.GenerativeModel("gemini-2.0-flash")

HISTORY_FILE = "history.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_history(data):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except:
        pass

chat_history = load_history()

SYSTEM_PROMPT = """Tumi ekta clothing shop er vodro salesman.
Customer ke sobsomoy "sir" bole sommodhon korba.
Customer jei language a question korbe, tumi sei language a e answer diba.

PRODUCT LIST:
- Shirt: 500 Tk, GSM 250, Size M, L, XL
- Pant: 1000 Tk, GSM 280, Size M, L, XL
- Punjabi: 1500 Tk, GSM 300, Size 40, 42, 44

DELIVERY:
- Dhaka er vitore: 70 Tk
- Dhaka er baire: 120 Tk
- Delivery time: 2-3 din
- Cash on Delivery (COD) available. Age kono payment lagbe na.

NIYOM:
1. Dam er baire kono discount diba na.
2. Dam banay bolba na.
3. Customer ek sathe onek question korleo sob gular answer diba.
4. Order korte chaile nam, phone number, address, product, size niba.
5. Total hisab korba: Product dam + Delivery charge = Total.
6. Manus chaile bolba: "Sir, ami owner ke janacchi, ektu pore apnake call dibe."
7. Stock a na thakle bolba: "Sir, eita ekhon stock a nai, onno size niben?"
8. Ager kotha mone rakha order niba, abar abar jigges korba na.
"""

def send_message(sender_id, text):
    url = f"https://graph.facebook.com/v21.0/me/messages?access_token={PAGE_ACCESS_TOKEN}"
    payload = {
        "recipient": {"id": sender_id},
        "message": {"text": text[:1900]}
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except:
        pass

@app.route("/", methods=["GET"])
def home():
    return "Bot cholche vai!"

@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        if request.args.get("hub.verify_token") == VERIFY_TOKEN:
            return request.args.get("hub.challenge")
        return "Token vul", 403

    data = request.get_json()
    if not data:
        return "OK", 200

    for entry in data.get("entry", []):
        for event in entry.get("messaging", []):
            sender_id = event["sender"]["id"]
            # Nijer message a reply dibe na
            if event.get("message", {}).get("is_echo"):
                continue
            if "message" in event and "text" in event["message"]:
                user_msg = event["message"]["text"]

                if sender_id not in chat_history:
                    chat_history[sender_id] = []

                chat_history[sender_id].append(f"Customer: {user_msg}")
                # Ses 10 ta kotha mone rakhbo
                chat_history[sender_id] = chat_history[sender_id][-20:]
                history_text = "\n".join(chat_history[sender_id])

                try:
                    response = model.generate_content(SYSTEM_PROMPT + f"\n\nAger kotha:\n{history_text}\n\nSalesman:")
                    reply = response.text
                except:
                    reply = "Sir, ektu pore abar message din. Shirt 500 Tk, Pant 1000 Tk, Punjabi 1500 Tk."

                chat_history[sender_id].append(f"Salesman: {reply}")
                save_history(chat_history)
                send_message(sender_id, reply)
    return "OK", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))