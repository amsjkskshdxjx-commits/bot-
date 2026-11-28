import os, threading, time, requests
from flask import Flask

app = Flask(__name__)

# ========== НАСТРОЙКИ ==========
# Возвращаем полную ссылку с фильтром по серверу (как на твоем скриншоте)
API_URL = "https://grnd.gg/api/admin/complaints?status=0&server=%7B%22ru%22:%5B15%5D%7D"

COOKIE_STRING = os.environ.get("SITE_COOKIE", "i18n_redirected=ru; grnd_sid=s%3A40NkB67qmnr3AOxDbMym8TG-S-ybyaoA.3wNpVjs1yXjEGCb66xoVYat8b0WgGNi5sX1LsL7FcTc; filters:/admin/complaints:region=%5B%22ru%22%5D; filters:/admin/complaints:server=%7B%22ru%22%3A%5B15%5D%7D")

HEADERS = {
    "Cookie": COOKIE_STRING,
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://grnd.gg/admin/complaints"
}

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")
# ===============================

# Переменная для хранения ID сообщения, которое мы будем редактировать
status_message_id = None

def send_or_edit_status(text):
    global status_message_id
    url = f"https://api.telegram.org/bot{TG_TOKEN}/"
    
    try:
        if status_message_id is None:
            # Если сообщения еще нет, отправляем новое
            res = requests.post(url + "sendMessage", json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"}, timeout=10).json()
            if res.get("ok"):
                status_message_id = res["result"]["message_id"]
        else:
            # Если сообщение уже есть, просто редактируем его
            requests.post(url + "editMessageText", json={"chat_id": TG_CHAT_ID, "message_id": status_message_id, "text": text, "parse_mode": "Markdown"}, timeout=10)
    except Exception as e:
        print("Ошибка ТГ:", e)

# Храним ID жалоб, которые мы уже видели (чтобы не дублировать)
sent_ids = set()

def poll():
    # Отправляем первое сообщение со статусом
    send_or_edit_status("🚀 *Бот запущен!*\nПроверяю сайт...")
    
    while True:
        try:
            r = requests.get(API_URL, headers=HEADERS, timeout=10)
            
            if r.status_code == 200:
                data = r.json()
                complaints = data if isinstance(data, list) else data.get("data", [])
                count = len(complaints)
                
                # Формируем текст статуса в зависимости от ситуации
                if count > 0:
                    status_text = f"📊 *Статус:* В работе\n\n🔍 Вижу *{count}* новых жалоб на сайте."
                else:
                    status_text = "📊 *Статус:* Ожидание\n\n✅ Сейчас новых жалоб нет."
                
                # Обновляем статусное сообщение (редактируем)
                send_or_edit_status(status_text)
                
                # Если появились новые жалобы, отправляем их отдельными сообщениями
                for c in complaints:
                    cid = int(c.get("id", 0))
                    if cid not in sent_ids:
                        username = c.get('user', c.get('username', c.get('author', 'Неизвестно')))
                        reason = c.get('reason', c.get('text', c.get('comment', 'Нет текста')))
                        text = f"🚨 **Новая жалоба!**\n\n🆔 ID: `{cid}`\n👤 От: `{username}`\n📝 Причина: {reason}\n\n🔗 [Перейти](https://grnd.gg/complaints/{cid})"
                        
                        try:
                            requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"}, timeout=10)
                            sent_ids.add(cid)
                            print(f"Отправлена жалоба: {cid}")
                        except Exception as e:
                            print(f"Не удалось отправить жалобу {cid}: {e}")

            else:
                # Если сайт выдал ошибку (например, 404 или 401)
                send_or_edit_status(f"⚠️ *Ошибка доступа к сайту!*\nКод: {r.status_code}. Проверь Cookie.")
                
        except Exception as e:
            print("Ошибка в цикле:", e)
            send_or_edit_status(f"💥 *Ошибка кода:*\n`{e}`")
            
        time.sleep(30) # Проверка каждые 30 секунд

# Запускаем бота в фоне
threading.Thread(target=poll, daemon=True).start()

@app.route("/")
def index():
    return "Bot is running!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
