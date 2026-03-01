# Telegram бот Nixewe с интеграцией DeepSeek
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, BaseFilter
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import BOT_TOKEN, FREE_LIMIT, SUBSCRIPTION_PRICE, CRYPTO_WALLET, SUBSCRIPTION_PRICE_USDT, ADMIN_IDS, BOT_NAME
from database import init_db, get_or_create_user, get_today_requests_count, add_request, is_premium, set_premium, get_user_stats, get_all_users, get_user_by_id, add_payment, get_all_payments, add_daily_bonus, get_bonus_status
from nixewe_client import nixewe_ai
from games import start_guess_number, guess_number_attempt, start_quiz, quiz_attempt, start_cities, cities_attempt, stop_game

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Системный промпт для бота
SYSTEM_PROMPT = """Ты Nixewe AI — умный, дружелюбный и креативный виртуальный помощник.
Твоя задача — помогать пользователям отвечать на вопросы, решать задачи и просто общаться.

Твои принципы:
- Отвечай подробно, но по делу
- Будь дружелюбным и поддерживающим
- Если не знаешь ответа — скажи честно, но предложи варианты где найти
- Используй эмодзи для красоты
- Общайся на языке пользователя"""


# === ФИЛЬТРЫ ===

class IsAdmin(BaseFilter):
    """Фильтр для администраторов"""
    async def __call__(self, message: types.Message) -> bool:
        return message.from_user.id in ADMIN_IDS


# === КЛАВИАТУРЫ ===

def get_main_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    """Основная клавиатура"""
    kb = [
        [KeyboardButton(text="💬 Задать вопрос"), KeyboardButton(text="🎁 Бонус")],
        [KeyboardButton(text="📊 Моя статистика"), KeyboardButton(text="🎮 Игры")],
        [KeyboardButton(text="⭐ Премиум"), KeyboardButton(text="ℹ️ О боте")],
        [KeyboardButton(text="💬 Поддержка")]
    ]
    if is_admin:
        kb.append([KeyboardButton(text="🔧 Админ-панель")])
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def get_games_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с играми"""
    kb = [
        [KeyboardButton(text="🔢 Угадай число")],
        [KeyboardButton(text="🧠 Викторина")],
        [KeyboardButton(text="🌍 Города")],
        [KeyboardButton(text="📋 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def get_admin_keyboard() -> ReplyKeyboardMarkup:
    """Админ-панель"""
    kb = [
        [KeyboardButton(text="👥 Все пользователи")],
        [KeyboardButton(text="💰 Все платежи")],
        [KeyboardButton(text="📋 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def get_payment_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для оплаты"""
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Оплата криптой (USDT TRC20)", callback_data="pay_crypto")
    builder.button(text="❌ Отмена", callback_data="cancel_payment")
    builder.adjust(1)
    return builder.as_markup()


def get_premium_features_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с премиум функциями"""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔥 Оформить подписку", callback_data="buy_subscription")
    return builder.as_markup()


# === ОБРАБОТЧИКИ КОМАНД ===

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Обработчик команды /start"""
    user = get_or_create_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )
    
    is_admin = message.from_user.id in ADMIN_IDS
    
    welcome_text = f"""
👋 Привет, {message.from_user.first_name}!

Я <b>Nixewe AI</b> — твой персональный интеллектуальный помощник.

🎯 <b>Что я умею:</b>
• Отвечать на любые вопросы
• Помогать с задачами и идеями
• Генерировать текст и код
• Поддерживать диалог

📊 <b>Бесплатно:</b> {FREE_LIMIT} запросов в день
⭐ <b>Премиум:</b> безлимитные запросы + VIP-доступ

Нажми «💬 Задать вопрос» чтобы начать!
    """
    
    await message.answer(
        welcome_text,
        parse_mode="HTML",
        reply_markup=get_main_keyboard(is_admin)
    )


@dp.message(Command("admin"))
async def cmd_admin(message: types.Message):
    """Админ-команда для выдачи премиума"""
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("❌ Доступ запрещён")
        return
    
    # Формат: /admin give <user_id> [days]
    args = message.text.split()
    
    if len(args) < 3 or args[1] != "give":
        await message.answer(
            "🔧 <b>Админ-команды:</b>\n\n"
            "<code>/admin give &lt;user_id&gt; [days]</code> — выдать премиум\n"
            "<code>/admin list</code> — все пользователи\n"
            "<code>/admin stats</code> — статистика бота",
            parse_mode="HTML"
        )
        return
    
    if args[1] == "give":
        try:
            target_user_id = int(args[2])
            days = int(args[3]) if len(args) > 3 else 30
            
            set_premium(target_user_id, days)
            
            await message.answer(
                f"✅ Премиум выдан!\n\n"
                f"👤 Пользователь: <code>{target_user_id}</code>\n"
                f"📅 Дней: {days}",
                parse_mode="HTML"
            )
            
            # Уведомляем пользователя
            try:
                await bot.send_message(
                    target_user_id,
                    f"⭐ Вам выдана премиум-подписка на {days} дн.!\n\n"
                    f"Спасибо за оплату! Приятного использования {BOT_NAME}."
                )
            except:
                pass
        except ValueError:
            await message.answer("❌ Неверный формат. Используйте: /admin give <user_id> [days]")
        except Exception as e:
            await message.answer(f"❌ Ошибка: {e}")
    
    elif args[1] == "list":
        users = get_all_users()
        users_text = "👥 <b>Все пользователи:</b>\n\n"
        for u in users:
            status = "⭐" if u['is_premium'] else "🆓"
            username = f"@{u['username']}" if u['username'] else u['first_name']
            users_text += f"{status} ID: <code>{u['user_id']}</code> — {username}\n"
        await message.answer(users_text, parse_mode="HTML")
    
    elif args[1] == "stats":
        users = get_all_users()
        total = len(users)
        premium_count = sum(1 for u in users if u['is_premium'])
        await message.answer(
            f"📊 <b>Статистика бота:</b>\n\n"
            f"👥 Всего пользователей: {total}\n"
            f"⭐ Премиум: {premium_count}\n"
            f"🆓 Бесплатных: {total - premium_count}",
            parse_mode="HTML"
        )


@dp.message(Command("game"))
async def cmd_game(message: types.Message):
    """Команда для запуска игр"""
    args = message.text.split()
    
    if len(args) < 2:
        await message.answer(
            "🎮 <b>Игры</b>\n\n"
            "<code>/game guess_number</code> - Угадай число\n"
            "<code>/game quiz</code> - Викторина\n"
            "<code>/game cities</code> - Города\n"
            "<code>/game stop</code> - Завершить игру",
            parse_mode="HTML"
        )
        return
    
    game_name = args[1]
    
    if game_name == 'guess_number':
        await message.answer(start_guess_number(message.from_user.id), parse_mode="HTML")
    elif game_name == 'quiz':
        await message.answer(start_quiz(message.from_user.id), parse_mode="HTML")
    elif game_name == 'cities':
        await message.answer(start_cities(message.from_user.id), parse_mode="HTML")
    elif game_name == 'stop':
        await message.answer(stop_game(message.from_user.id), parse_mode="HTML")
    else:
        await message.answer(f"❌ Игра '{game_name}' не найдена")


@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""
    help_text = f"""
ℹ️ <b>Помощь по боту {BOT_NAME}</b>

<b>Команды:</b>
/start — Запустить бота
/help — Показать эту справку
/stats — Моя статистика
/premium — Информация о подписке

<b>Как использовать:</b>
1. Нажми «💬 Задать вопрос»
2. Введи свой вопрос
3. Получи ответ от AI

<b>Лимиты:</b>
• Бесплатно: {FREE_LIMIT} запросов/день
• Премиум: безлимитно
    """
    
    await message.answer(help_text, parse_mode="HTML")


@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    """Обработчик команды /stats"""
    stats = get_user_stats(message.from_user.id)
    
    stats_text = f"""
📊 <b>Твоя статистика</b>

📝 Запросов сегодня: {stats['today_requests']}/{FREE_LIMIT}
📈 Всего запросов: {stats['total_requests']}
⭐ Премиум: {'✅ Да' if stats['is_premium'] else '❌ Нет'}
🎁 Осталось бесплатных: {stats['remaining_free']}
    """
    
    await message.answer(stats_text, parse_mode="HTML")


@dp.message(Command("premium"))
async def cmd_premium(message: types.Message):
    """Обработчик команды /premium"""
    premium_text = f"""
⭐ <b>Премиум подписка Nixewe AI</b>

🎁 <b>Преимущества:</b>
• ✅ Безлимитные запросы
• ✅ Приоритетная обработка
• ✅ Ранний доступ к новым функциям
• ✅ VIP-поддержка 24/7

💰 <b>Цена:</b> {SUBSCRIPTION_PRICE}₽ или {SUBSCRIPTION_PRICE_USDT} USDT (TRC20)

Оплатите и напишите @n1xewe для активации!
    """
    
    await message.answer(premium_text, parse_mode="HTML", reply_markup=get_premium_features_keyboard())


# === ОБРАБОТЧИКИ СООБЩЕНИЙ ===

@dp.message()
async def handle_message(message: types.Message):
    """Обработчик текстовых сообщений"""
    user_id = message.from_user.id
    text = message.text
    is_admin = user_id in ADMIN_IDS
    
    # Проверяем, не играет ли пользователь
    from games import game_states
    if user_id in game_states:
        game = game_states[user_id]
        
        # Кнопка "Назад" завершает игру
        if text == "📋 Назад":
            stop_game(user_id)
            await message.answer(
                "📋 Возврат в главное меню",
                reply_markup=get_main_keyboard(is_admin)
            )
            return
        
        if game['game'] == 'guess_number':
            try:
                guess = int(text)
                response = guess_number_attempt(user_id, guess)
                await message.answer(response, parse_mode="HTML", reply_markup=get_games_keyboard())
                return
            except ValueError:
                await message.answer("❌ Введи число!", reply_markup=get_games_keyboard())
                return
        
        elif game['game'] == 'quiz':
            response = quiz_attempt(user_id, text)
            await message.answer(response, parse_mode="HTML", reply_markup=get_games_keyboard())
            return
        
        elif game['game'] == 'cities':
            response = cities_attempt(user_id, text)
            await message.answer(response, parse_mode="HTML", reply_markup=get_games_keyboard())
            return
    
    # Получаем информацию о пользователе
    user = get_or_create_user(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )
    
    # Обработка кнопок главного меню
    if text == "💬 Задать вопрос":
        await message.answer(
            "✍️ Напиши свой вопрос, и я отвечу!",
            reply_markup=types.ReplyKeyboardRemove()
        )
        return
    
    if text == "📊 Моя статистика":
        stats = get_user_stats(user_id)
        stats_text = f"""
📊 <b>Твоя статистика</b>

📝 Запросов сегодня: {stats['today_requests']}/{FREE_LIMIT}
📈 Всего запросов: {stats['total_requests']}
⭐ Премиум: {'✅ Да' if stats['is_premium'] else '❌ Нет'}
🎁 Осталось бесплатных: {stats['remaining_free']}
{f"📅 Подписка до: {stats['subscription_end']}" if stats['subscription_end'] else ""}
        """
        await message.answer(stats_text, parse_mode="HTML", reply_markup=get_main_keyboard(is_admin))
        return
    
    if text == "⭐ Премиум":
        premium_text = f"""
⭐ <b>Премиум подписка</b>

💰 Цена: {SUBSCRIPTION_PRICE}₽ или {SUBSCRIPTION_PRICE_USDT} USDT (TRC20)

🎁 Преимущества:
• Безлимитные запросы
• Приоритетная обработка
• Ранний доступ к функциям

💳 <b>Реквизиты для оплаты (USDT TRC20):</b>
<code>{CRYPTO_WALLET}</code>

После оплаты напишите @n1xewe с подтверждением!
        """
        await message.answer(
            premium_text,
            parse_mode="HTML",
            reply_markup=get_premium_features_keyboard()
        )
        return
    
    if text == "💬 Поддержка":
        support_text = f"""
💬 <b>Поддержка Nixewe AI</b>

Есть вопросы или предложения?

📬 <b>Связаться с разработчиком:</b>
@n1xewe

⏱️ <b>Время ответа:</b>
Обычно в течение 1-2 часов

📋 <b>Перед обращением:</b>
• Проверьте /stats
• Опишите проблему подробно
• Приложите скриншот если возможно
        """
        await message.answer(support_text, parse_mode="HTML", reply_markup=get_main_keyboard(is_admin))
        return
    
    if text == "🎁 Бонус":
        bonus = get_bonus_status(user_id)
        if bonus['available']:
            add_daily_bonus(user_id)
            await message.answer(
                "🎉 <b>Ежедневный бонус получен!</b>\n\n"
                "Вам начислен +1 бесплатный запрос!\n"
                "Заходите каждый день за бонусами! 🎁",
                parse_mode="HTML",
                reply_markup=get_main_keyboard(is_admin)
            )
        else:
            await message.answer(
                "⏰ <b>Бонус уже получен!</b>\n\n"
                "Вы уже забрали ежедневный бонус сегодня.\n"
                "Заходите завтра за новым! 🌅",
                parse_mode="HTML",
                reply_markup=get_main_keyboard(is_admin)
            )
        return
    
    if text == "🎮 Игры":
        games_text = """
🎮 <b>Игры в Nixewe AI</b>

Выберите игру:

🔢 <b>Угадай число</b>
Я загадываю число от 1 до 100.
У тебя 10 попыток!

🧠 <b>Викторина</b>
3 вопроса на эрудицию.
Набери максимум очков!

🌍 <b>Города</b>
Классическая игра в слова.
Назови город на последнюю букву!

📝 <i>Выбери игру внизу!</i>
        """
        await message.answer(games_text, parse_mode="HTML", reply_markup=get_games_keyboard())
        return
    
    if text == "📋 Назад":
        await message.answer(
            "📋 Возврат в главное меню",
            reply_markup=get_main_keyboard(is_admin)
        )
        return
    
    # Обработка кнопок игр
    if text == "🔢 Угадай число":
        await message.answer(start_guess_number(user_id), parse_mode="HTML", reply_markup=get_games_keyboard())
        return
    
    if text == "🧠 Викторина":
        await message.answer(start_quiz(user_id), parse_mode="HTML", reply_markup=get_games_keyboard())
        return
    
    if text == "🌍 Города":
        await message.answer(start_cities(user_id), parse_mode="HTML", reply_markup=get_games_keyboard())
        return
    
    if text == "ℹ️ О боте":
        about_text = f"""
<b>Nixewe AI</b> — твой персональный интеллектуальный помощник 🧠

✨ <b>Возможности:</b>
• Отвечает на любые вопросы
• Помогает с учёбой и работой
• Генерирует идеи и тексты
• Поддерживает диалог

💎 <b>Nixewe AI</b> — это современный ИИ,
который всегда на твоей стороне!

Разработчик: @n1xewe
        """
        await message.answer(about_text, parse_mode="HTML", reply_markup=get_main_keyboard(is_admin))
        return
    
    # Обработка админ-кнопок
    if text == "🔧 Админ-панель" and is_admin:
        await message.answer(
            "🔧 <b>Админ-панель</b>\n\nВыберите действие:",
            parse_mode="HTML",
            reply_markup=get_admin_keyboard()
        )
        return
    
    if text == "👥 Все пользователи" and is_admin:
        users = get_all_users()
        users_text = "👥 <b>Все пользователи:</b>\n\n"
        for u in users:
            status = "⭐" if u['is_premium'] else "🆓"
            username = f"@{u['username']}" if u['username'] else u['first_name']
            users_text += f"{status} ID: <code>{u['user_id']}</code> — {username}\n"
        
        await message.answer(users_text, parse_mode="HTML", reply_markup=get_admin_keyboard())
        return
    
    if text == "💰 Все платежи" and is_admin:
        payments = get_all_payments()
        if not payments:
            await message.answer("💰 Платежей пока нет", reply_markup=get_admin_keyboard())
            return
        
        payments_text = "💰 <b>Все платежи:</b>\n\n"
        for p in payments:
            status_icon = "✅" if p['status'] == 'paid' else "⏳" if p['status'] == 'pending' else "❌"
            username = f"@{p['username']}" if p['username'] else p['first_name']
            payments_text += f"{status_icon} #{p['id']} | {username} | {p['amount']}₽ | {p['status']}\n"
        
        await message.answer(payments_text, parse_mode="HTML", reply_markup=get_admin_keyboard())
        return
    
    if text == "📋 Назад" and is_admin:
        await message.answer(
            "📋 Возврат в главное меню",
            reply_markup=get_main_keyboard(is_admin)
        )
        return
    
    # Если это не кнопка меню — обрабатываем как запрос к AI
    # Проверяем лимиты
    if not is_premium(user_id):
        today_requests = get_today_requests_count(user_id)
        if today_requests >= FREE_LIMIT:
            await message.answer(
                f"""
⚠️ <b>Лимит исчерпан!</b>

Вы использовали все {FREE_LIMIT} бесплатных запросов сегодня.

🎁 Оформите премиум за {SUBSCRIPTION_PRICE}₽ ({SUBSCRIPTION_PRICE_USDT} USDT) для безлимитного доступа!
                """,
                parse_mode="HTML",
                reply_markup=get_premium_features_keyboard()
            )
            return
    
    # Отправляем статус "печатает"
    await bot.send_chat_action(message.chat.id, "typing")
    
    # Получаем ответ от Nixewe AI
    ai_response = nixewe_ai.chat(text, SYSTEM_PROMPT)
    
    # Сохраняем запрос в базу
    add_request(user_id, text, ai_response)
    
    # Отправляем ответ (без HTML парсинга чтобы не было ошибок с кодом)
    await message.answer(
        f"🤖 Nixewe AI:\n\n{ai_response}",
        reply_markup=get_main_keyboard(is_admin)
    )


# === ОБРАБОТЧИКИ CALLBACK ===

@dp.callback_query()
async def handle_callback(callback: types.CallbackQuery):
    """Обработчик callback-запросов"""
    
    if callback.data == "buy_subscription":
        await callback.message.answer(
            f"""
💳 <b>Оформление подписки</b>

💰 Цена: {SUBSCRIPTION_PRICE}₽ или {SUBSCRIPTION_PRICE_USDT} USDT (TRC20)

📬 <b>Реквизиты для оплаты (USDT TRC20):</b>
<code>{CRYPTO_WALLET}</code>

1. Скопируйте адрес кошелька
2. Отправьте {SUBSCRIPTION_PRICE_USDT} USDT в сети TRC20
3. Напишите @n1xewe с подтверждением оплаты

После проверки вы получите премиум на 30 дней!
            """,
            parse_mode="HTML"
        )
        await callback.answer()
    
    elif callback.data == "pay_crypto":
        await callback.message.answer(
            f"""
💳 <b>Оплата криптовалютой</b>

💰 Сумма: {SUBSCRIPTION_PRICE_USDT} USDT (TRC20)
📬 Кошелёк: <code>{CRYPTO_WALLET}</code>

⚠️ <b>Важно:</b>
• Отправляйте только в сети TRC20
• После оплаты напишите @n1xewe

📋 <b>Инструкция:</b>
1. Откройте свой TRC20 кошелёк
2. Вставьте адрес получателя
3. Укажите сумму: {SUBSCRIPTION_PRICE_USDT} USDT
4. Подтвердите транзакцию
5. Отправьте скриншот @n1xewe
            """,
            parse_mode="HTML"
        )
        await callback.answer()
    
    elif callback.data == "cancel_payment":
        await callback.message.edit_text("❌ Оплата отменена")
        await callback.answer()
    
    elif callback.data.startswith("admin_give_premium_"):
        # Выдача премиума админом
        if callback.from_user.id not in ADMIN_IDS:
            await callback.answer("❌ Доступ запрещён", show_alert=True)
            return
        
        target_user_id = int(callback.data.split("_")[-1])
        set_premium(target_user_id, days=30)
        await callback.message.answer(f"✅ Премиум выдан пользователю ID: <code>{target_user_id}</code>", parse_mode="HTML")
        await callback.answer()


# === ЗАПУСК ===

async def main():
    """Основная функция запуска"""
    # Инициализация базы данных
    init_db()
    print(f"🚀 Бот {BOT_NAME} запущен...")
    
    # Удаление вебхука и запуск поллинга
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
