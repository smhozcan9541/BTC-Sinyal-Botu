import os
import requests

token = os.environ.get("TELEGRAM_TOKEN", "")
chat_id = os.environ.get("CHAT_ID", "")

print("Token uzunlugu:", len(token))
print("Chat ID:", chat_id)

r = requests.post(
    f"https://telegram.org{token}/sendMessage",
    data={"chat_id": chat_id, "text": "🧪 TEST MESAJI GELDI!"},
    timeout=10
)
print("Telegram Cevabi:", r.status_code, r.text)
