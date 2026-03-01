# Dockerfile для Render.com
FROM python:3.11-slim

# Рабочая директория
WORKDIR /app

# Копируем requirements
COPY requirements-hf.txt requirements.txt

# Устанавливаем зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем файлы бота
COPY bot.py .
COPY config.py .
COPY database.py .
COPY nixewe_client.py .
COPY games.py .

# Переменные окружения
ENV PYTHONUNBUFFERED=1

# Порт для health check
EXPOSE 8080

# Простой HTTP сервер для health check
RUN apt-get update && apt-get install -y nginx

# Запускаем бота и nginx для health check
CMD nginx && python bot.py
