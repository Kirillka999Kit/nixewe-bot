# База данных для бота Nixewe
import sqlite3
from datetime import datetime, date
from typing import Optional, Tuple

DB_NAME = "nixewe.db"


def init_db():
    """Инициализация базы данных"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            is_premium BOOLEAN DEFAULT FALSE,
            subscription_end DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Таблица запросов
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            request_text TEXT,
            response_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    
    # Таблица платежей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount INTEGER,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    
    conn.commit()
    conn.close()


def get_or_create_user(user_id: int, username: str = None, first_name: str = None) -> dict:
    """Получить или создать пользователя"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    if row is None:
        cursor.execute("""
            INSERT INTO users (user_id, username, first_name)
            VALUES (?, ?, ?)
        """, (user_id, username, first_name))
        conn.commit()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
    
    conn.close()
    
    return {
        "user_id": row[0],
        "username": row[1],
        "first_name": row[2],
        "is_premium": bool(row[3]),
        "subscription_end": row[4],
        "created_at": row[5]
    }


def get_today_requests_count(user_id: int) -> int:
    """Получить количество запросов пользователя за сегодня"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    today = date.today().isoformat()
    
    cursor.execute("""
        SELECT COUNT(*) FROM requests 
        WHERE user_id = ? AND DATE(created_at) = ?
    """, (user_id, today))
    
    count = cursor.fetchone()[0]
    conn.close()
    
    return count


def add_request(user_id: int, request_text: str, response_text: str):
    """Добавить запрос в базу данных"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO requests (user_id, request_text, response_text)
        VALUES (?, ?, ?)
    """, (user_id, request_text, response_text))
    
    conn.commit()
    conn.close()


def is_premium(user_id: int) -> bool:
    """Проверить, есть ли у пользователя подписка"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT is_premium, subscription_end FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    conn.close()
    
    if row is None:
        return False
    
    is_premium_status = bool(row[0])
    subscription_end = row[1]
    
    # Если подписка активна
    if is_premium_status and subscription_end:
        end_date = datetime.fromisoformat(subscription_end).date()
        if end_date >= date.today():
            return True
        else:
            # Подписка истекла
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET is_premium = FALSE WHERE user_id = ?", (user_id,))
            conn.commit()
            conn.close()
            return False
    
    return False


def set_premium(user_id: int, days: int = 30):
    """Установить премиум-статус пользователю"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    subscription_end = date.today().replace(day=1)
    # Добавляем дни к текущей дате
    from datetime import timedelta
    subscription_end = date.today() + timedelta(days=days)
    
    cursor.execute("""
        UPDATE users 
        SET is_premium = TRUE, subscription_end = ?
        WHERE user_id = ?
    """, (subscription_end.isoformat(), user_id))
    
    conn.commit()
    conn.close()


def add_payment(user_id: int, amount: int) -> int:
    """Добавить платёж и вернуть его ID"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO payments (user_id, amount)
        VALUES (?, ?)
    """, (user_id, amount))
    
    payment_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return payment_id


def update_payment_status(payment_id: int, status: str):
    """Обновить статус платежа"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE payments SET status = ? WHERE id = ?
    """, (status, payment_id))
    
    conn.commit()
    conn.close()


def get_user_stats(user_id: int) -> dict:
    """Получить статистику пользователя"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Всего запросов
    cursor.execute("SELECT COUNT(*) FROM requests WHERE user_id = ?", (user_id,))
    total_requests = cursor.fetchone()[0]
    
    # Запросов сегодня
    today_requests = get_today_requests_count(user_id)
    
    # Премиум статус
    premium = is_premium(user_id)
    
    # Дата окончания подписки
    cursor.execute("SELECT subscription_end FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    subscription_end = row[0] if row else None
    
    conn.close()
    
    return {
        "total_requests": total_requests,
        "today_requests": today_requests,
        "is_premium": premium,
        "remaining_free": max(0, 10 - today_requests) if not premium else "∞",
        "subscription_end": subscription_end
    }


def get_all_users() -> list:
    """Получить всех пользователей"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT user_id, username, first_name, is_premium, subscription_end, created_at FROM users")
    rows = cursor.fetchall()
    
    conn.close()
    
    return [
        {
            "user_id": row[0],
            "username": row[1],
            "first_name": row[2],
            "is_premium": bool(row[3]),
            "subscription_end": row[4],
            "created_at": row[5]
        }
        for row in rows
    ]


def get_user_by_id(user_id: int) -> Optional[dict]:
    """Получить пользователя по ID"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    conn.close()
    
    if row:
        return {
            "user_id": row[0],
            "username": row[1],
            "first_name": row[2],
            "is_premium": bool(row[3]),
            "subscription_end": row[4],
            "created_at": row[5]
        }
    return None


def get_all_payments() -> list:
    """Получить все платежи"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT p.id, p.user_id, u.username, u.first_name, p.amount, p.status, p.created_at
        FROM payments p
        LEFT JOIN users u ON p.user_id = u.user_id
        ORDER BY p.created_at DESC
    """)
    rows = cursor.fetchall()
    
    conn.close()
    
    return [
        {
            "id": row[0],
            "user_id": row[1],
            "username": row[2],
            "first_name": row[3],
            "amount": row[4],
            "status": row[5],
            "created_at": row[6]
        }
        for row in rows
    ]


def add_daily_bonus(user_id: int) -> bool:
    """Добавить ежедневный бонус (возвращает True если получен)"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    from datetime import date, timedelta
    today = date.today()
    
    # Проверяем последний бонус
    cursor.execute("""
        SELECT created_at FROM requests 
        WHERE user_id = ? AND request_text = 'daily_bonus'
        ORDER BY created_at DESC LIMIT 1
    """, (user_id,))
    row = cursor.fetchone()
    
    if row:
        last_bonus = datetime.fromisoformat(row[0]).date()
        if last_bonus >= today:
            conn.close()
            return False  # Уже получил сегодня
    
    # Добавляем бонус (бесплатный запрос сверх лимита)
    cursor.execute("""
        INSERT INTO requests (user_id, request_text, response_text)
        VALUES (?, ?, ?)
    """, (user_id, 'daily_bonus', 'daily_bonus_received'))
    
    conn.commit()
    conn.close()
    return True


def get_bonus_status(user_id: int) -> dict:
    """Получить статус бонусов"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    from datetime import date
    today = date.today()
    
    cursor.execute("""
        SELECT COUNT(*) FROM requests 
        WHERE user_id = ? AND request_text = 'daily_bonus' AND DATE(created_at) = ?
    """, (user_id, today.isoformat()))
    
    received_today = cursor.fetchone()[0]
    conn.close()
    
    return {
        "received_today": received_today > 0,
        "available": received_today == 0
    }
