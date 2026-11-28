import os, threading, time, requests
from flask import Flask

app = Flask(__name__)

# ========== НАСТРОЙКИ ==========
API_URL = "https://grnd.gg/api/admin/complaints?status=0"
COOKIE_STRING = os.environ.get("SITE_COOKIE", "i18n_redirected=ru; grnd_sid=s%3A40NkB67qmnr3AOxDbMym8TG-S-ybyaoA.3wNpVjs1yXjEGCb66xoVYat8b0WgGNi5sX1LsL7FcTc; filters:/admin/complaints:region=%5B%22ru%22%5D; filters:/admin/complaints:server=%7B%22ru%22%3A%5B15%5D%7D")

HEADERS = {
    "Cookie": COOKIE_STRING,
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Origin": "https://grnd.gg",
    "Referer": "https://grnd.gg/admin/complaints",
    "X-Requested-With": "XMLHttpRequest",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin"
}

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")
SITE_DOMAIN = "https://grnd.gg"
# ===============================

def send_tg_message(text):
    try:
        requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"},
            timeout=10
        )
    except Exception as e:
        print("Ошибка отправки в ТГ:", e)

# Здесь мы храним ID жалоб, которые УЖЕ отправили
sent_ids = set()

def poll_complaints():
    send_tg_message("✅ *Бот запущен (режим отправки всех новых)!*")
    print("Бот запущен...")
    
    while True:
        try:
            r = requests.get(API_URL, headers=HEADERS, timeout=10)
            if r.status_code == 200:
                data = r.json()
                complaints = data if isinstance(data, list) else data.get("data", [])
                
                # Отправляем в лог, сколько жалоб видит бот (для проверки)
                print(f"Проверка: найдено {len(complaints)} жалоб.")
                
                for c in complaints:
                    cid_str = c.get("id")
                    if cid_str is None: continue
                    cid = int(cid_str)
                    
                    # Если этой жалобы еще нет в нашем списке отправленных
                    if cid not in sent_ids:
                        username = c.get('user', c.get('username', c.get('author', 'Неизвестно')))
                        reason = c.get('reason', c.get('text', c.get('comment', 'Нет текста')))
                        
                        text = f"🚨 **Новая жалоба!**\n\n🆔 ID: `{cid}`\n👤 От: `{username}`\n📝 Причина: {reason}\n\n🔗 [Перейти]({SITE_DOMAIN}/complaints/{cid})"
                        send_tg_message(text)
                        print(f"Отправлено: {cid}")
                        
                        # Добавляем в список, чтобы не отправлять повторно
                        sent_ids.add(cid)
            else:
                print(f"Ошибка получения данных: {r.status_code}")
        except Exception as e:
            print("Ошибка в цикле:", e)
        time.sleep(30) # Проверка каждые 30 секунд

# Запускаем бота в фоне
threading.Thread(target=poll_complaints, daemon=True).start()

@app.route("/")
def index():
    return "Bot is running!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
