import asyncio
import os
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

# Загружаем токен из .env
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    print("❌ Ошибка: токен бота не найден в файле .env")
    exit(1)

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Хранилище данных (в памяти)
users_data = {}

def get_user_data(user_id: int):
    """Получить или создать данные пользователя"""
    if user_id not in users_data:
        users_data[user_id] = {
            "count": 0,
            "last_reminder": datetime.now(),
            "snooze_until": None
        }
    return users_data[user_id]

def reset_daily_count(user_id: int):
    """Сбросить счётчик, если наступил новый день"""
    data = get_user_data(user_id)
    today = datetime.now().date()
    if data.get("last_reset") != today:
        data["count"] = 0
        data["last_reset"] = today

def create_main_keyboard():
    """Создать клавиатуру с кнопками"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Да"), KeyboardButton(text="⏳ Позже")]
        ],
        resize_keyboard=True
    )
    return keyboard

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Команда /start - приветствие"""
    user_id = message.from_user.id
    get_user_data(user_id)
    reset_daily_count(user_id)
    
    await message.answer(
        f"Привет, {message.from_user.first_name}! 💧\n\n"
        "Я буду напоминать тебе пить воду каждые 2 часа.\n"
        "Нажми кнопку, когда выпьешь стакан, или попроси напомнить позже.\n\n"
        f"Сегодня выпито стаканов: 0",
        reply_markup=create_main_keyboard()
    )

@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    """Команда /stats - показать статистику"""
    user_id = message.from_user.id
    data = get_user_data(user_id)
    reset_daily_count(user_id)
    
    await message.answer(
        f"📊 Статистика за сегодня:\n"
        f"Выпито стаканов: {data['count']} 💧\n"
        f"Цель: 8 стаканов в день"
    )

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Команда /help - справка"""
    await message.answer(
        "🤖 Команды бота:\n\n"
        "/start - Запустить бота\n"
        "/stats - Показать статистику за день\n"
        "/help - Справка\n\n"
        "Используй кнопки '✅ Да' и '⏳ Позже' для ответа на напоминания."
    )

@dp.message(lambda msg: msg.text == "✅ Да")
async def handle_yes(message: types.Message):
    """Пользователь выпил воду"""
    user_id = message.from_user.id
    data = get_user_data(user_id)
    reset_daily_count(user_id)
    
    data["count"] += 1
    data["last_reminder"] = datetime.now()
    data["snooze_until"] = None
    
    await message.answer(
        f"Отлично! 💧 Стакан засчитан.\n"
        f"Всего выпито сегодня: {data['count']} стаканов\n\n"
        f"{'🎯 Цель достигнута!' if data['count'] >= 8 else 'Продолжай в том же духе!'}",
        reply_markup=create_main_keyboard()
    )

@dp.message(lambda msg: msg.text == "⏳ Позже")
async def handle_snooze(message: types.Message):
    """Пользователь попросил напомнить позже"""
    user_id = message.from_user.id
    data = get_user_data(user_id)
    
    # Напомнить через 30 минут
    data["snooze_until"] = datetime.now() + timedelta(minutes=30)
    
    await message.answer(
        "⏳ Хорошо, напомню через 30 минут!",
        reply_markup=create_main_keyboard()
    )

async def send_reminders():
    """Фоновая задача: отправлять напоминания каждые 2 часа"""
    while True:
        now = datetime.now()
        
        for user_id, data in users_data.items():
            reset_daily_count(user_id)
            
            # Проверяем, нужно ли отправить напоминание
            should_remind = False
            
            # Обычное напоминание каждые 2 часа
            if data["snooze_until"] is None:
                if (now - data["last_reminder"]).total_seconds() >= 7200:  # 2 часа
                    should_remind = True
            # Отложенное напоминание через 30 минут
            else:
                if now >= data["snooze_until"]:
                    should_remind = True
                    data["snooze_until"] = None
            
            if should_remind:
                try:
                    await bot.send_message(
                        user_id,
                        f"⏰ Время выпить стакан воды! Ты выпил?\n\n"
                        f"Сегодня выпито: {data['count']} стаканов",
                        reply_markup=create_main_keyboard()
                    )
                    data["last_reminder"] = now
                except Exception as e:
                    print(f"Ошибка отправки пользователю {user_id}: {e}")
        
        # Проверять каждую минуту
        await asyncio.sleep(60)

async def main():
    """Запуск бота"""
    print("🤖 Бот запущен! Ожидаю команды...")
    
    # Запускаем фоновую задачу напоминаний
    asyncio.create_task(send_reminders())
    
    # Запускаем polling
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())