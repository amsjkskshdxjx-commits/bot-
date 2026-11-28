def poll():
    # Отправляем первое сообщение со статусом
    send_or_edit_status("🚀 *Бот запущен!*\nПроверяю сайт...")
    
    while True:
        try:
            # Делаем запрос
            r = requests.get(API_URL, headers=HEADERS, timeout=10)
            
            # Если пришел 404, ждем 5 секунд и пробуем еще раз (обходим защиту)
            if r.status_code == 404:
                time.sleep(5)
                r = requests.get(API_URL, headers=HEADERS, timeout=10)
            
            if r.status_code == 200:
                data = r.json()
                complaints = data if isinstance(data, list) else data.get("data", [])
                count = len(complaints)
                
                if count > 0:
                    status_text = f"📊 *Статус:* В работе\n\n🔍 Вижу *{count}* новых жалоб на сайте."
                else:
                    status_text = "📊 *Статус:* Ожидание\n\n✅ Сейчас новых жалоб нет."
                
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
                            print(f"Не удалось отправить жалобу {cid}: {e}")

            else:
                # Если после повторной попытки снова не 200
                send_or_edit_status(f"⚠️ *Ошибка доступа к сайту!*\nКод: {r.status_code}.\nСайт блокирует запросы. Пробую снова...")
                
        except Exception as e:
            print("Ошибка в цикле:", e)
            send_or_edit_status(f"💥 *Ошибка кода:*\n`{e}`")
            
        time.sleep(30) # Проверка каждые 30 секунд
