import os, threading, time, requests
from flask import Flask

app = Flask(__name__)

# ========== НАСТРОЙКИ ==========
# Ссылка на API (оставляем как есть)
API_URL = "https://grnd.gg/api/admin/complaints?status=0"

# Вставляем куки напрямую (потом мы их спрячем в Render)
COOKIE_STRING = "i18n_redirected=ru; grnd_sid=s%3A40NkB67qmnr3AOxDbMym8TG-S-ybyaoA.3wNpVjs1yXjEGCb66xoVYat8b0WgGNi5sX1LsL7FcTc; filters:/admin/complaints:region=%5B%22ru%22%5D; filters:/admin/complaints:server=%7B%22ru%22%3A%5B15%5D%7D"

HEADERS = {
    "Cookie": COOKIE_STRING,
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Origin": "https://grnd.gg",
    "Referer": "https://grnd.gg/admin/complaints",
    "X-Requested-With": "XMLHttpRequest"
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

last_id = None

def poll_complaints():
    global last_id
    
    send_tg_message("✅ *Бот перезапущен с новыми куки!*\nПроверяю доступ к сайту...")
    print("Бот запущен...")
    
    try:
        r = requests.get(API_URL, headers=HEADERS, timeout=10)
        print(f"Статус ответа сайта: {r.status_code}")
        
        if r.status_code == 200:
            data = r.json()
            complaints = data if isinstance(data, list) else data.get("data", [])
            if complaints:
                last_id = max([int(c.get("id", 0)) for c in complaints])
                print(f"Успех! Найден последний ID: {last_id}")
                send_tg_message(f"✅ Доступ к сайту есть! Последняя жалоба ID: {last_id}")
            else:
                send_tg_message("✅ Доступ есть, но жалоб пока нет (пустой список).")
        else:
            print(f"Ошибка доступа. Код: {r.status_code}. Текст: {r.text[:200]}")
            send_tg_message(f"⚠️ Ошибка доступа к сайту (Код {r.status_code}).")
    except Exception as e:
        print("Ошибка инициализации:", e)
        send_tg_message(f"⚠️ Ошибка при подключении: {e}")

    # Основной цикл
    while True:
        try:
            r = requests.get(API_URL, headers=HEADERS, timeout=10)
            if r.status_code == 200:
                data = r.json()
                complaints = data if isinstance(data, list) else data.get("data", [])
                for c in complaints:
                    cid_str = c.get("id")
                    if cid_str is None: continue
                    cid = int(cid_str)
                    if last_id is None:
                        last_id = cid
                    elif cid > last_id:
                        username = c.get('user', c.get('username', c.get('author', 'Неизвестно')))
                        reason = c.get('reason', c.get('text', c.get('comment', 'Нет текста')))
                        
                        text = f"🚨 **Новая жалоба!**\n\n🆔 ID: `{cid}`\n👤 От: `{username}`\n📝 Причина: {reason}\n\n🔗 [Перейти]({SITE_DOMAIN}/complaints/{cid})"
                        send_tg_message(text)
                        print(f"Отправлено: {cid}")
                        last_id = cid
            else:
                print(f"Ошибка получения данных в цикле: {r.status_code}")
        except Exception as e:
            print("Ошибка в цикле:", e)
        time.sleep(60)

threading.Thread(target=poll_complaints, daemon=True).start()

@app.route("/")
def index():
    return "Bot is running!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
