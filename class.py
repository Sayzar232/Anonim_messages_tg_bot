from aiogram import Dispatcher, Bot, types, F
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import logging
import asyncio
import os
from dotenv import load_dotenv
import json
from aiohttp import web

load_dotenv()

logging.basicConfig(level=logging.INFO)

bot = Bot(token=os.getenv("TOKEN"))
dp = Dispatcher()

ALLOWED_UPDATES = ["message", "callback_query"]

# Переносим инициализацию persons в отдельную функцию
def get_persons():
    persons_str = os.getenv("PERSONS")
    if persons_str:
        return json.loads(persons_str)
    return {}

# Функция для создания клавиатуры
def create_keyboard():
    persons = get_persons()
    builder = InlineKeyboardBuilder()
    
    for i in persons.keys():
        builder.button(text=i.capitalize(), callback_data=i)
    
    builder.adjust(3)
    return builder.as_markup()

# Определяем состояния
class Form(StatesGroup):
    waiting_for_recipient = State()  # Ожидаем выбора получателя
    waiting_for_message = State()    # Ожидаем сообщение для отправки

@dp.message(CommandStart())
async def start_cmd(message: types.Message, state: FSMContext):
    await state.set_state(Form.waiting_for_recipient)
    await message.answer(
        "Привет! этот бот может анонимно отправлять сообщения и фото\n\n"
        "Выбери кому ты хочешь отправить сообщение👇", 
        reply_markup=create_keyboard()
    )

@dp.callback_query(Form.waiting_for_recipient)
async def handle_callbacks(callback: CallbackQuery, state: FSMContext):
    try:
        data = callback.data
        persons = get_persons()
        
        if data not in persons:
            await callback.answer("Ошибка: получатель не найден")
            return
        
        # Сохраняем выбранного пользователя в состоянии
        await state.update_data(recipient=data)
        await state.set_state(Form.waiting_for_message)
        
        await callback.message.answer("Отправьте сообщение")
        await callback.answer()
    except Exception as e:
        logging.error(f"Ошибка в обработке callback: {e}")
        await callback.answer("Произошла ошибка")

@dp.message(F.text, Form.waiting_for_message)
async def send_message(message: types.Message, state: FSMContext):
    try:
        # Получаем сохраненного получателя из состояния
        data = await state.get_data()
        recipient = data.get('recipient')
        persons = get_persons()

        if recipient in persons:
            await bot.send_message(
                chat_id=persons.get(recipient), 
                text=f"✉Вам пришло сообщение: {message.text}" if recipient != "почему(группа класса)" else f"Кто-то отправил сообщение: {message.text}"
            )

            await state.set_state(Form.waiting_for_recipient)
            await message.answer(
                "Сообщение отправлено! Выберите нового получателя.", 
                reply_markup=create_keyboard()
            )
        else:
            await message.answer("Ошибка: получатель не найден")
    except Exception as e:
        logging.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка при отправке сообщения 😢")

@dp.message(F.photo, Form.waiting_for_message)
async def send_photo(message: types.Message, state: FSMContext):
    try:
        data = await state.get_data()
        recipient = data.get('recipient')
        persons = get_persons()

        if recipient in persons:
            photo = message.photo[-1]
            await bot.send_photo(
                chat_id=persons.get(recipient), 
                photo=photo.file_id, 
                caption=f"Вам пришло анонимное фото: {message.caption}" if recipient != "почему(группа класса)" else f"Кто-то отправил фото: {message.caption}"
            )
            await state.set_state(Form.waiting_for_recipient)
            await message.answer(
                "Сообщение отправлено! Выберите нового получателя.", 
                reply_markup=create_keyboard()
            )
        else:
            await message.answer("Ошибка: получатель не найден")
    except Exception as e:
        logging.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка при отправке сообщения 😢")

@dp.message(F.video, Form.waiting_for_message)
async def send_video(message: types.Message, state: FSMContext):
    try:
        data = await state.get_data()
        recipient = data.get('recipient')
        persons = get_persons()

        if recipient in persons:
            video = message.video
            await bot.send_video(
                chat_id=persons.get(recipient), 
                video=video.file_id, 
                caption=f"Вам пришло анонимное видео: {message.caption}" if recipient != "почему(группа класса)" else f"Кто-то отправил видео: {message.caption}"
            )
            await state.set_state(Form.waiting_for_recipient)
            await message.answer(
                "Сообщение отправлено! Выберите нового получателя.", 
                reply_markup=create_keyboard()
            )
        else:
            await message.answer("Ошибка: получатель не найден")
    except Exception as e:
        logging.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка при отправке сообщения 😢")

async def on_startup(app):
    try:
        # Автоматически определяем URL на Render
        service_name = os.getenv('RENDER_SERVICE_NAME', 'anonim-messages-tg-bot')
        webhook_path = os.getenv('WEBHOOK_PATH', 'webhook')
        
        webhook_url = f"https://{service_name}.onrender.com/{webhook_path}"
        
        await bot.set_webhook(
            url=webhook_url,
            secret_token=os.getenv('WEBHOOK_SECRET', ''),
            drop_pending_updates=True,
            allowed_updates=ALLOWED_UPDATES
        )
        logging.info(f"Webhook установлен на {webhook_url}")
        logging.info(f"Persons: {get_persons()}")
    except Exception as e:
        logging.error(f"Ошибка при установке webhook: {e}")

async def on_shutdown(app):
    try:
        await bot.delete_webhook()
        logging.info("Webhook удален")
    except Exception as e:
        logging.error(f"Ошибка при удалении webhook: {e}")

async def handle_webhook(request):
    try:
        data = await request.json()
        update = types.Update(**data)
        await dp.feed_update(bot, update)
        return web.Response(text="OK")
    except Exception as e:
        logging.error(f"Ошибка обработки webhook: {e}")
        return web.Response(status=400, text="Error")

async def health_check(request):
    return web.Response(text="Bot is running!")

async def create_app():
    app = web.Application()
    
    # Регистрируем обработчики
    webhook_path = os.getenv('WEBHOOK_PATH', 'webhook')
    app.router.add_post(f'/{webhook_path}', handle_webhook)
    app.router.add_get('/health', health_check)
    
    # Регистрируем startup/shutdown обработчики
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    
    return app

async def main():
    """Основная функция запуска"""
    app = await create_app()
    
    # Создаем runner для правильного управления жизненным циклом
    runner = web.AppRunner(app)
    await runner.setup()
    
    # Настраиваем сайт
    site = web.TCPSite(
        runner, 
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('PORT', 10000))
    )
    
    await site.start()
    print(f"Сервер запущен на порту {os.getenv('PORT', 10000)}")
    
    # Бесконечный цикл чтобы сервер не завершался
    try:
        await asyncio.Future()  # Бесконечное ожидание
    except KeyboardInterrupt:
        pass
    finally:
        await runner.cleanup()

if __name__ == "__main__":
    # Запускаем сервер
    asyncio.run(main())