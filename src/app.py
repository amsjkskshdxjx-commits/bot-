import os, threading, time, requests
from flask import Flask

app = Flask(__name__)

# ========== НАСТРОЙКИ ==========
API_URL = "https://grnd.gg/api/admin/complaints?status=0&server=%7B%22ru%22:%5B15%5D%7D"

HEADERS = {
    "Cookie": os.environ.get("SITE_COOKIE", ""), 
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")
SITE_DOMAIN = "https://grnd.gg"
# ===============================

# Функция для отправки сообщений в ТГ (чтобы не дублировать код)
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
    
    # 1. Отправляем сообщение, что бот запустился
    print("Отправка приветственного сообщения в ТГ...")
    send_tg_message("✅ *Бот успешно запущен и привязан!*\nТеперь я буду присылать сюда новые жалобы с сайта.")
    
    print("Бот запущен, начинаю проверку жалоб...")
    
    # 2. Инициализация (получаем текущий ID, чтобы не спамить старыми)
    try:
        r = requests.get(API_URL, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            data = r.json()
            complaints = data if isinstance(data, list) else data.get("data", [])
            if complaints:
                last_id = max([int(c.get("id", 0)) for c in complaints])
                print(f"Инициализация: найден последний ID: {last_id}")
        else:
            print(f"Ошибка старта (Код {r.status_code}). Проверьте Cookie.")
            send_tg_message(f"⚠️ *Внимание!* Ошибка доступа к сайту (Код {r.status_code}). Возможно, устарели Cookie.")
    except Exception as e:
        print("Ошибка инициализации:", e)

    # 3. Основной цикл проверки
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
                        print(f"Отправлено уведомление по жалобе: {cid}")
                        last_id = cid
            else:
                print(f"Ошибка получения данных: {r.status_code}")
        except Exception as e:
            print("Ошибка в цикле:", e)
        time.sleep(60)

# Запускаем бота в фоне
threading.Thread(target=poll_complaints, daemon=True).start()

@app.route("/")
def index():
    return "Bot is running!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
