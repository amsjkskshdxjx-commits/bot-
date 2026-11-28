import os, threading, time, requests
from flask import Flask

app = Flask(__name__)

# ========== НАСТРОЙКИ ==========
API_URL = "https://grnd.gg/api/admin/complaints?status=0&server=%7B%22ru%22:%5B15%5D%7D"

COOKIE_STRING = os.environ.get("SITE_COOKIE", "i18n_redirected=ru; grnd_sid=s%3A40NkB67qmnr3AOxDbMym8TG-S-ybyaoA.3wNpVjs1yXjEGCb66xoVYat8b0WgGNi5sX1LsL7FcTc; filters:/admin/complaints:region=%5B%22ru%22%5D; filters:/admin/complaints:server=%7B%22ru%22%3A%5B15%5D%7D")

HEADERS = {
    "Cookie": COOKIE_STRING,
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 YaBrowser/26.11.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Encoding": "gzip, deflate, br",
    "Accept-Language": "ru,en;q=0.9",
    "Origin": "https://grnd.gg",
    "Referer": "https://grnd.gg/admin/complaints",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin"
}

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")

# Список бесплатных российских прокси (HTTP/HTTPS)
PROXIES = [
    "http://185.253.219.98:8080",   # Москва
    "http://109.248.154.226:3128",  # Санкт-Петербург
    "http://46.191.197.121:8080",   # Екатеринбург
    "http://94.198.40.13:8080"      # Новосибирск
]
# ===============================

status_message_id = None

def send_or_edit_status(text):
    global status_message_id
    url = f"https://api.telegram.org/bot{TG_TOKEN}/"
    try:
        if status_message_id is None:
            res = requests.post(url + "sendMessage", json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"}, timeout=10).json()
            if res.get("ok"):
                status_message_id = res["result"]["message_id"]
        else:
            requests.post(url + "editMessageText", json={"chat_id": TG_CHAT_ID, "message_id": status_message_id, "text": text, "parse_mode": "Markdown"}, timeout=10)
    except Exception as e:
        print("Ошибка ТГ:", e)

sent_ids = set()

def poll():
    send_or_edit_status("🚀 *Бот запущен!*\nИщу рабочий прокси...")
    
    while True:
        success = False
        for proxy in PROXIES:
            try:
                proxy_dict = {"http": proxy, "https": proxy}
                r = requests.get(API_URL, headers=HEADERS, proxies=proxy_dict, timeout=10)
                
                if r.status_code == 200:
                    data = r.json()
                    complaints = data if isinstance(data, list) else data.get("data", [])
                    count = len(complaints)
                    
                    if count > 0:
                        status_text = f"📊 *Статус:* В работе (Прокси: {proxy.split(':')[1]})\n\n🔍 Вижу *{count}* новых жалоб."
                    else:
                        status_text = f"📊 *Статус:* Ожидание (Прокси: {proxy.split(':')[1]})\n\n✅ Жалоб нет."
                    
                    send_or_edit_status(status_text)
                    
                    for c in complaints:
                        cid = int(c.get("id", 0))
                        if cid not in sent_ids:
                            username = c.get('user', c.get('username', c.get('author', 'Неизвестно')))
                            reason = c.get('reason', c.get('text', c.get('comment', 'Нет текста')))
                            text = f"🚨 **Новая жалоба!**\n\n🆔 ID: `{cid}`\n👤 От: `{username}`\n📝 Причина: {reason}\n\n🔗 [Перейти](https://grnd.gg/complaints/{cid})"
                            
                            try:
                                requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"}, timeout=10)
                                sent_ids.add(cid)
                            except Exception as e:
                                print(f"Ошибка ТГ: {e}")
                    
                    success = True
                    break # Если сработало, выходим из цикла прокси
                    
            except requests.exceptions.RequestException:
                continue # Если прокси не работает, пробуем следующий
                
        if not success:
            send_or_edit_status("⚠️ *Все прокси не работают.*\nПробую снова через 30 секунд...")
            
        time.sleep(30)

threading.Thread(target=poll, daemon=True).start()

@app.route("/")
def index():
    return "Bot is running!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
