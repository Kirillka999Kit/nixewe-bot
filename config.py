# Конфигурация бота Nixewe AI
import os

# Telegram Bot Token (из переменных окружения)
BOT_TOKEN = os.getenv("BOT_TOKEN", "8736368048:AAGmERN642L0lCjo1GAnC8-nlV_DpWo8TX0")

# Groq API Key (из переменных окружения)
API_KEY = os.getenv("API_KEY", "")

# Groq API URL
API_URL = "https://api.groq.com/openai/v1/chat/completions"

# Модель Groq
MODEL_NAME = "llama-3.3-70b-versatile"

# Лимит бесплатных запросов в день
FREE_LIMIT = 10

# Цена подписки (в рублях)
SUBSCRIPTION_PRICE = 299

# Цена подписки в USDT (TRC20)
SUBSCRIPTION_PRICE_USDT = 3.5

# Криптокошелёк для оплаты (TRC20)
CRYPTO_WALLET = "TFQEGk3vFkdimguS3F5Ko1ugBqzT6376JR"

# Название бота
BOT_NAME = "Nixewe AI"

# Описание бота
BOT_DESCRIPTION = "Персональный интеллектуальный помощник"

# ID администраторов (из переменных окружения)
ADMIN_IDS = [8450586869]  # @n1xewe
