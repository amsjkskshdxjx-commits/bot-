import os, threading, time, requests
from flask import Flask

app = Flask(__name__)

API_URL = "https://grnd.gg/api/admin/complaints?status=0"
COOKIE_STRING = os.environ.get("SITE_COOKIE", "i18n_redirected=ru; grnd_sid=s%3A40NkB67qmnr3AOxDbMym8TG-S-ybyaoA.3wNpVjs1yXjEGCb66xoVYat8b0WgGNi5sX1LsL7FcTc; filters:/admin/complaints:region=%5B%22ru%22%5D; filters:/admin/complaints:server=%7B%22ru%22%3A%5B15%5D%7D")

HEADERS = {
    "Cookie": COOKIE_STRING,
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://grnd.gg/admin/complaints"
}

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")
SITE_DOMAIN = "https://grnd.gg"

def send_tg(text):
    try:
        requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", json={"chat_id": TG_CHAT_ID, "text": text}, timeout=10)
    except Exception as e:
        print("Ошибка ТГ:", e)

sent_ids = set()

def poll():
    send_tg("🚀 Бот запущен! Начинаю проверку каждые 30 секунд.")
    while True:
        try:
            r = requests.get(API_URL, headers=HEADERS, timeout=10)
            print(f"Статус ответа: {r.status_code}")
            
            if r.status_code == 200:
                data = r.json()
                complaints = data if isinstance(data, list) else data.get("data", [])
                print(f"Найдено жалоб: {len(complaints)}")
                
                # Отправляем отчет в ТГ, чтобы видеть, что цикл работает
                send_tg(f"🔍 Проверка: вижу {len(complaints)} жалоб.")
                
                for c in complaints:
                    cid = int(c.get("id", 0))
                    if cid not in sent_ids:
                        text = f"🚨 Жалоба ID: {cid}"
                        send_tg(text)
                        sent_ids.add(cid)
            else:
                send_tg(f"⚠️ Ошибка сайта: {r.status_code}")
        except Exception as e:
            print("Ошибка:", e)
            send_tg(f"💥 Ошибка кода: {e}")
            
        time.sleep(30)

threading.Thread(target=poll, daemon=True).start()

@app.route("/")
def index():
    return "Bot is running!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
