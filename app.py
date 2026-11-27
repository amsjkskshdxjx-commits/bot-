import os, threading, time, requests
from flask import Flask

app = Flask(__name__)

# ========== НАСТРОЙКИ ==========
# 1. Ссылка, которую вы скинули (уже вставлена)
API_URL = "https://grnd.gg/api/admin/complaints?status=0&server=%7B%22ru%22:%5B15%5D%7D"

# 2. Заголовки (Cookie обязательно добавим в Render)
HEADERS = {
    "Cookie": os.environ.get("SITE_COOKIE", ""), 
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# 3. Токен бота и Chat ID (добавим в Render)
TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")

# 4. Домен сайта для ссылки
SITE_DOMAIN = "https://grnd.gg"
# ===============================

last_id = None

def poll_complaints():
    global last_id
    print("Бот запущен, начинаю проверку...")
    
    # При первом запуске берем текущий максимальный ID, чтобы не спамить старыми жалобами
    try:
        r = requests.get(API_URL, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            data = r.json()
            # В зависимости от структуры JSON, список может быть сразу или внутри "data"
            complaints = data if isinstance(data, list) else data.get("data", [])
            
            if complaints:
                # Ищем максимальный ID
                last_id = max([int(c.get("id", 0)) for c in complaints])
                print(f"Инициализация: найден последний ID жалобы: {last_id}")
            else:
                print("Инициализация: жалоб пока нет.")
        else:
            print(f"Ошибка при старте (Код {r.status_code}). Проверьте Cookie.")
    except Exception as e:
        print("Ошибка инициализации:", e)

    while True:
        try:
            r = requests.get(API_URL, headers=HEADERS, timeout=10)
            if r.status_code == 200:
                data = r.json()
                complaints = data if isinstance(data, list) else data.get("data", [])
                
                for c in complaints:
                    # Пытаемся получить ID, если его нет - пропускаем
                    cid_str = c.get("id")
                    if cid_str is None:
                        continue
                    
                    cid = int(cid_str)
                    
                    if last_id is None:
                        last_id = cid
                    elif cid > last_id:
                        # Формируем сообщение
                        # ЗАМЕНИТЕ поля ниже, если в JSON они называются иначе (например, 'text' на 'reason')
                        username = c.get('user', c.get('username', c.get('author', 'Неизвестно')))
                        reason = c.get('reason', c.get('text', c.get('comment', 'Нет текста')))
                        
                        text = (
                            f"🚨 **Новая жалоба!**\n\n"
                            f"🆔 ID: `{cid}`\n"
                            f"👤 От: `{username}`\n"
                            f"📝 Причина: {reason}\n\n"
                            f"🔗 [Перейти к жалобе]({SITE_DOMAIN}/complaints/{cid})"
                        )
                        
                        # Отправка в ТГ
                        requests.post(
                            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                            json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"},
                            timeout=10
                        )
                        print(f"Отправлено уведомление по жалобе ID: {cid}")
                        last_id = cid
            else:
                print(f"Ошибка получения данных (Код {r.status_code})")
                
        except Exception as e:
            print("Ошибка в цикле опроса:", e)
        
        time.sleep(60) # Проверка раз в минуту

# Запускаем опрос в фоне
threading.Thread(target=poll_complaints, daemon=True).start()

@app.route("/")
def index():
    return "Bot is running!"
if __name__ == '_main__':
  app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 10000)))

if __name__ ==
