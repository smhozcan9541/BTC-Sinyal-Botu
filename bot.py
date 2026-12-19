import os
import requests

token = os.environ["TELEGRAM_TOKEN"].strip()
chat_id = os.environ["CHAT_ID"].strip()

r = requests.post(f"https://telegram.org{token}/sendMessage", data={"chat_id": chat_id, "text": "✅ KAPI AÇILDI KANKİ! Botun artık seninle konuşabiliyor!"}, timeout=10)
print("Sonuc:", r.status_code, r.text)
