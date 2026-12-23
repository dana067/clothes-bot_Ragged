import os
from dotenv import load_dotenv

# Читаем настройки из файла .env
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

if not BOT_TOKEN:
    raise SystemExit("Не найден BOT_TOKEN. Проверь файл .env")

if not ADMIN_ID or not ADMIN_ID.isdigit():
    raise SystemExit("Не найден ADMIN_ID (Telegram ID продавца, только цифры). Проверь файл .env")

ADMIN_ID = int(ADMIN_ID)

# Реквизиты для оплаты (одной строкой в .env), их бот отправляет пользователю по кнопке продавца
PAYMENT_INFO = os.getenv("PAYMENT_INFO") or "Реквизиты уточните у продавца."
