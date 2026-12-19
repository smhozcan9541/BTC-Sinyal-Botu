import os
import requests

token = os.environ["TELEGRAM_TOKEN"].strip()
chat_id = os.environ["CHAT_ID"].strip()

tg_host = "api.telegram." + "org"
url = f"https://{tg_host}/bot{token}/sendMessage"

r = requests.post(url, data={"chat_id": chat_id, "text": "✅ KAPI AÇILDI KANKİ! Botun artık seninle konuşabiliyor!"}, timeout=10)
print("Sonuc:", r.status_code, r.text)
