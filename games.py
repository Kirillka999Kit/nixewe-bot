# Мини-игры для Nixewe AI
import random

# Состояния игр по user_id
game_states = {}


def start_guess_number(user_id: int) -> str:
    """Начать игру 'Угадай число'"""
    number = random.randint(1, 100)
    game_states[user_id] = {
        'game': 'guess_number',
        'answer': number,
        'attempts': 0
    }
    return "🎮 <b>Угадай число!</b>\n\nЯ загадал число от 1 до 100.\nУ тебя 10 попыток.\n\nВводи число:"


def guess_number_attempt(user_id: int, guess: int) -> str:
    """Попытка угадать число"""
    if user_id not in game_states:
        return "❌ Игра не найдена. Начни заново: /game guess_number"
    
    game = game_states[user_id]
    game['attempts'] += 1
    attempts_left = 10 - game['attempts']
    
    if guess == game['answer']:
        del game_states[user_id]
        return f"🎉 <b>Победа!</b>\n\nТы угадал число {game['answer']} за {game['attempts']} попыток!"
    
    if attempts_left <= 0:
        answer = game['answer']
        del game_states[user_id]
        return f"❌ <b>Проигрыш!</b>\n\nЗакончились попытки.\nЯ загадал число {answer}."
    
    hint = "📈 Больше!" if guess < game['answer'] else "📉 Меньше!"
    return f"{hint}\n\nОсталось попыток: {attempts_left}"


def start_quiz(user_id: int) -> str:
    """Начать викторину"""
    questions = [
        {
            'q': 'Какая планета третья от Солнца?',
            'a': ['Земля', 'земля'],
            'options': ['Венера', 'Земля', 'Марс', 'Юпитер']
        },
        {
            'q': 'Сколько будет 2 + 2 * 2?',
            'a': ['6', 'шесть'],
            'options': ['6', '8', '10', '4']
        },
        {
            'q': 'Какой язык программирования используется для ботов Telegram?',
            'a': ['Python', 'python', 'Пайтон'],
            'options': ['Java', 'Python', 'C++', 'JavaScript']
        },
        {
            'q': 'Самая длинная река в мире?',
            'a': ['Амазонка', 'амазонка'],
            'options': ['Нил', 'Амазонка', 'Янцзы', 'Миссисипи']
        },
        {
            'q': 'В каком году начался Второй мировой войны?',
            'a': ['1939'],
            'options': ['1941', '1939', '1945', '1936']
        }
    ]
    
    game_states[user_id] = {
        'game': 'quiz',
        'questions': random.sample(questions, 3),
        'current': 0,
        'score': 0
    }
    
    q = game_states[user_id]['questions'][0]
    return f"🧠 <b>Вопрос 1/3</b>\n\n{q['q']}\n\nВарианты: {', '.join(q['options'])}"


def quiz_attempt(user_id: int, answer: str) -> str:
    """Ответ на вопрос викторины"""
    if user_id not in game_states or game_states[user_id]['game'] != 'quiz':
        return "❌ Игра не найдена. Начни заново: /game quiz"
    
    game = game_states[user_id]
    current_q = game['questions'][game['current']]
    
    # Проверяем ответ
    if answer.lower() in [a.lower() for a in current_q['a']]:
        game['score'] += 1
        result = "✅ Верно!"
    else:
        result = f"❌ Неверно! Правильный ответ: {current_q['a'][0]}"
    
    game['current'] += 1
    
    if game['current'] >= len(game['questions']):
        score = game['score']
        total = len(game['questions'])
        del game_states[user_id]
        return f"{result}\n\n🏁 <b>Игра окончена!</b>\n\nТвой счёт: {score}/{total}\n\n{'Отличный результат! 🎉' if score >= 2 else 'Попробуй ещё раз! 🎮'}"
    
    next_q = game['questions'][game['current']]
    return f"{result}\n\n🧠 <b>Вопрос {game['current'] + 1}/3</b>\n\n{next_q['q']}\n\nВарианты: {', '.join(next_q['options'])}"


def start_cities(user_id: int) -> str:
    """Начать игру в города"""
    game_states[user_id] = {
        'game': 'cities',
        'used_cities': set(),
        'last_letter': None
    }
    return "🌍 <b>Города!</b>\n\nНазови любой город. Я отвечу своим!\n\nПравила:\n• Город на последнюю букву\n• Без повторений\n\nТвой ход:"


def cities_attempt(user_id: int, city: str) -> str:
    """Ход в игре в города"""
    if user_id not in game_states or game_states[user_id]['game'] != 'cities':
        return "❌ Игра не найдена. Начни заново: /game cities"
    
    game = game_states[user_id]
    city = city.strip().title()
    
    # Проверка на повтор
    if city in game['used_cities']:
        return f"❌ {city} уже был! Назови другой город."
    
    # Проверка на первую букву
    if game['last_letter'] and not city.startswith(game['last_letter']):
        return f"❌ Город должен начинаться на '{game['last_letter']}'"
    
    # Добавляем город
    game['used_cities'].add(city)
    
    # Простая логика ответа бота (можно расширить)
    bot_cities = {
        'А': ['Амстердам', 'Афины', 'Астана'],
        'М': ['Москва', 'Минск', 'Мадрид'],
        'О': ['Осло', 'Одесса', 'Орёл'],
        'Н': ['Ницца', 'Нагойя', 'Нальчик'],
        'Ь': ['Тверь', 'Мурманск', 'Казань'],  # Ь пропускаем
        'Ы': ['Ыгыатта'],  # Редкая буква
        'Ъ': ['Подъёмск'],  # Очень редкая
    }
    
    last_letter = city[-1].upper()
    if last_letter == 'Ь':
        last_letter = city[-2].upper()
    
    # Выбираем город бота
    bot_city = None
    for letter, cities in bot_cities.items():
        if letter == last_letter or (last_letter not in bot_cities and letter == 'А'):
            bot_city = random.choice(cities)
            break
    
    if not bot_city:
        bot_city = "Амстердам"  # Дефолт
    
    game['used_cities'].add(bot_city)
    game['last_letter'] = bot_city[-1].upper()
    if game['last_letter'] == 'Ь':
        game['last_letter'] = bot_city[-2].upper()
    
    return f"✅ {city}\n\n🤖 Мой город: {bot_city}\n\nТвой ход на '{game['last_letter']}'"


def stop_game(user_id: int) -> str:
    """Завершить игру"""
    if user_id in game_states:
        del game_states[user_id]
    return "🛑 Игра завершена.\n\nНачни новую: /game"
