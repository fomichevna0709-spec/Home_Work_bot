import asyncio
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiohttp import web

from config import BOT_TOKEN
from database import init_db, add_homework, get_schedule, toggle_task_status
from ocr_handler import extract_text_from_image
from parser import parse_homework

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- КЛАВИАТУРЫ ---

def get_main_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📝 Записать ДЗ"), KeyboardButton(text="📅 Показать ДЗ")],
            [KeyboardButton(text="❓ Помощь")]
        ],
        resize_keyboard=True
    )
    return keyboard

def get_task_inline_keyboard(task_id, is_completed):
    btn_text = "✅ Выполнено" if is_completed == 0 else "↩️ Отменить"
    callback_data = f"toggle_{task_id}"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=btn_text, callback_data=callback_data)]
    ])
    return keyboard

# --- ОБРАБОТЧИКИ ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.reply("👋 Привет! Я твой помощник для домашки.\nВыбери действие внизу 👇", reply_markup=get_main_keyboard())

@dp.message(Command("menu"))
async def cmd_menu(message: types.Message):
    await message.reply("Меню:", reply_markup=get_main_keyboard())

@dp.message(lambda msg: msg.text == "❓ Помощь" or msg.text == "/help")
async def cmd_help(message: types.Message):
    help_text = (
        "📚 **Как пользоваться ботом:**\n\n"
        "1. Нажми **'📝 Записать ДЗ'** и отправь фото или текст.\n"
        "2. Нажми **'📅 Показать ДЗ'**, чтобы увидеть список и отметить выполнение.\n"
        "3. Используй кнопки под задачами, чтобы отмечать прогресс."
    )
    await message.reply(help_text, parse_mode="Markdown")

@dp.message(lambda msg: msg.text == "📅 Показать ДЗ" or msg.text == "/schedule")
async def cmd_schedule(message: types.Message):
    current_date = datetime.now().strftime("%Y-%m-%d")
    tasks = get_schedule(message.from_user.id, current_date)
    
    if not tasks:
        await message.reply("✨ На сегодня заданий нет. Можешь быть свободен!")
        return

    # tasks - это список кортежей: (id, subject, task, date, is_completed)
    total_tasks = len(tasks)
    
    # is_completed находится под индексом 4
    completed_tasks = sum(1 for t in tasks if t[4] == 1)
    
    # Расчет процентов
    percent = int((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0
    
    # Статус-бар
    bar_length = 10
    filled = int(bar_length * percent / 100)
    bar = "█" * filled + "░" * (bar_length - filled)
    
    header = f"📅 **Расписание на {current_date}**\n"
    progress_line = f"📊 Прогресс: [{bar}] {percent}% ({completed_tasks}/{total_tasks})\n\n"
    
    await message.reply(header + progress_line, parse_mode="Markdown")
    
    for task in tasks:
        task_id = task[0]
        subject = task[1]
        task_text = task[2]
        is_completed = task[4]
        
        status_icon = "✅" if is_completed == 1 else "⬜"
        full_task_text = f"{status_icon} *{subject}*: {task_text}"
        
        kb = get_task_inline_keyboard(task_id, is_completed)
        await message.reply(full_task_text, parse_mode="Markdown", reply_markup=kb)

@dp.callback_query(lambda c: c.data.startswith('toggle_'))
async def process_toggle(callback: types.CallbackQuery):
    task_id = int(callback.data.split('_')[1])
    new_status = toggle_task_status(task_id)
    
    if new_status is not None:
        kb = get_task_inline_keyboard(task_id, new_status)
        try:
            await callback.message.edit_reply_markup(reply_markup=kb)
            await callback.answer(f"Статус изменен: {'выполнено' if new_status == 1 else 'отменено'}")
        except Exception as e:
            await callback.answer("Ошибка обновления")
            
        # Проверка на полное выполнение
        current_date = datetime.now().strftime("%Y-%m-%d")
        all_tasks = get_schedule(callback.from_user.id, current_date)
        if all_tasks:
            total = len(all_tasks)
            done = sum(1 for t in all_tasks if t[4] == 1)
            if done == total and total > 0:
                await callback.message.answer("🎉 **ПОЗДРАВЛЯЮ!** Все задания выполнены.\n🕺 **Можешь быть свободен!**")
    else:
        await callback.answer("Задача не найдена")

@dp.message(lambda msg: msg.text == "📝 Записать ДЗ")
async def start_adding_hw(message: types.Message):
    await message.reply("Жду фото или текст (формат: `Предмет: Задание`)...")

@dp.message(lambda msg: msg.photo)
async def handle_photo(message: types.Message):
    processing_msg = await message.reply("📷 Распознаю...")
    try:
        photo = message.photo[-1]
        file = await bot.get_file(photo.file_id)
        await bot.download_file(file.file_path, "temp.jpg")
        text = extract_text_from_image("temp.jpg")
        os.remove("temp.jpg")
        
        subject, task = parse_homework(text)
        if subject and task:
            current_date = datetime.now().strftime("%Y-%m-%d")
            add_homework(message.from_user.id, subject, task, current_date)
            await processing_msg.edit_text(f"✅ Добавлено: *{subject}*", parse_mode="Markdown")
        else:
            await processing_msg.edit_text("❌ Не распознал. Напиши текстом.")
    except Exception as e:
        await processing_msg.edit_text(f"⚠️ Ошибка: {e}")

@dp.message(lambda msg: not msg.photo and not msg.text.startswith("/") and msg.text not in ["📝 Записать ДЗ", "📅 Показать ДЗ", "❓ Помощь"])
async def handle_text(message: types.Message):
    subject, task = parse_homework(message.text)
    if subject and task:
        current_date = datetime.now().strftime("%Y-%m-%d")
        add_homework(message.from_user.id, subject, task, current_date)
        await message.reply(f"✅ Сохранено: *{subject}*", parse_mode="Markdown")
    else:
        await message.reply("❌ Формат: `Предмет: Задание`")

async def main():
    init_db()
    print("Бот запущен...")
    
    # Запускаем веб-сервер для пингов в отдельной задаче
    from web_server import init_app
    app = await init_app()
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()
    print("Веб-сервер запущен на порту 8080")
    
    # Запускаем бота
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())