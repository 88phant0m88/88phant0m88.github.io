#!/usr/bin/env python3
"""ElyaGift bot для Termux: тег @ElyaGift_bot в любом чате -> подарок с кнопкой.

Токен: переменная окружения BOT_TOKEN или файл token.txt рядом со скриптом.
Зависимостей нет — только стандартная библиотека Python.
"""
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = pathlib.Path(__file__).resolve().parent
GIFT_URL = "https://88phant0m88.github.io/gift/"
TEXT = "У меня для тебя кое-что маленькое и очень нежное 🤍"
BTN_TEXT = "Открыть, милая 🐰"
BOT_USERNAME = "@AgentPhantoma_bot"
OFFSET_FILE = BASE / "offset.txt"


def get_token():
    t = os.environ.get("BOT_TOKEN", "").strip()
    if t:
        return t
    f = BASE / "token.txt"
    if f.exists():
        return f.read_text(encoding="utf-8").strip()
    sys.exit("Нет токена. Выполни: export BOT_TOKEN='твой_токен'  или создай token.txt рядом со скриптом.")


API = "https://api.telegram.org/bot" + get_token()


def call(method, payload):
    req = urllib.request.Request(
        API + "/" + method,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=70) as r:
        return json.load(r)


def gift_markup(private):
    if private:
        btn = {"text": BTN_TEXT, "web_app": {"url": GIFT_URL}}
    else:
        btn = {"text": BTN_TEXT, "url": GIFT_URL}
    return {"inline_keyboard": [[btn]]}


def handle_message(msg):
    chat = msg.get("chat", {})
    text = msg.get("text") or ""
    private = chat.get("type") == "private"
    cmd = text.strip().split(maxsplit=1)[0].split("@")[0].lower() if text.strip().startswith("/") else ""
    if private and cmd in {"/start", "/gift", "/подарок"}:
        call("sendMessage", {"chat_id": chat["id"], "text": TEXT, "reply_markup": gift_markup(True)})
        print(f"[{cmd}] подарок отправлен в личку chat_id={chat['id']}")
    elif BOT_USERNAME.lower() in text.lower():
        call("sendMessage", {
            "chat_id": chat["id"],
            "text": TEXT,
            "reply_markup": gift_markup(private),
            "reply_parameters": {"message_id": msg["message_id"]},
        })
        print(f"[mention] подарок отправлен в чат chat_id={chat['id']}")


def handle_guest(msg):
    qid = msg.get("guest_query_id")
    if not qid:
        return
    result = {
        "type": "article",
        "id": uuid.uuid4().hex,
        "title": "Подарок 🤍",
        "description": "Маленький сюрприз для тебя",
        "input_message_content": {
            "message_text": TEXT,
            "link_preview_options": {"is_disabled": True},
        },
        "reply_markup": gift_markup(False),
    }
    call("answerGuestQuery", {"guest_query_id": qid, "result": result})
    print(f"[guest] ответ на тег отправлен (query_id={qid[:12]}...)")


def load_offset():
    try:
        return int(OFFSET_FILE.read_text().strip())
    except (OSError, ValueError):
        return None


def save_offset(offset):
    OFFSET_FILE.write_text(str(offset), encoding="utf-8")


def main():
    me = call("getMe", {})["result"]
    print(f"Бот @{me['username']} запущен. Guest queries: {me.get('supports_guest_queries')}")
    if not me.get("supports_guest_queries"):
        print("ВНИМАНИЕ: Guest Mode выключен. Включи его в BotFather MiniApp: t.me/Botfather?startapp -> настройки бота -> Guest Mode.")
    try:
        call("setMyCommands", {"commands": [
            {"command": "start", "description": "Открыть подарок 🐰"},
            {"command": "gift", "description": "Подарок 🐰"},
        ]})
        print("Меню команд обновлено")
    except Exception as e:
        print("Не удалось обновить меню команд:", e)
    offset = load_offset()
    while True:
        try:
            payload = {"timeout": 50, "allowed_updates": ["message", "guest_message"]}
            if offset is not None:
                payload["offset"] = offset
            updates = call("getUpdates", payload)["result"]
            for u in updates:
                offset = u["update_id"] + 1
                save_offset(offset)
                try:
                    if "guest_message" in u:
                        handle_guest(u["guest_message"])
                    elif "message" in u:
                        handle_message(u["message"])
                except urllib.error.HTTPError as e:
                    print("Ошибка ответа:", e.read().decode("utf-8", "replace")[:300])
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            print("HTTP ошибка:", e.code, body)
            if e.code == 409:
                sys.exit("Другой экземпляр бота уже запущен (409 Conflict). Останови его и запусти снова.")
            time.sleep(5)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            print("Сеть недоступна, повтор через 5 с:", e)
            time.sleep(5)
        except KeyboardInterrupt:
            print("Остановлено.")
            break


if __name__ == "__main__":
    main()
