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
#web из aiohttp для хостинга
from aiohttp import web

load_dotenv()

logging.basicConfig(level=logging.INFO)

bot = Bot(token=os.getenv("TOKEN"))
dp = Dispatcher()

builder = InlineKeyboardBuilder()

persons_str = os.getenv("PERSONS")
if persons_str:
    persons = json.loads(persons_str)


for i in persons.keys():
    builder.button(text=i.capitalize(), callback_data=i)

builder.adjust(3)

# Определяем состояния
class Form(StatesGroup):
    waiting_for_recipient = State()  # Ожидаем выбора получателя
    waiting_for_message = State()    # Ожидаем сообщение для отправк=


@dp.message(CommandStart())
async def start_cmd(message: types.Message, state: FSMContext):
    await state.set_state(Form.waiting_for_recipient)
    await message.answer(
        "Привет! этот бот может анонимно отправлять сообщения и фото\n\n"
        "Выбери кому ты хочешь отправить сообщение👇", 
        reply_markup=builder.as_markup()
    )


@dp.callback_query(Form.waiting_for_recipient)
async def handle_callbacks(callback: CallbackQuery, state: FSMContext):
    data = callback.data
    
    # Сохраняем выбранного пользователя в состоянии
    await state.update_data(recipient=data)
    await state.set_state(Form.waiting_for_message)
    
    await callback.message.answer("Отправьте сообщение")
    await callback.answer()


@dp.message(F.text, Form.waiting_for_message)
async def send_message(message: types.Message, state: FSMContext):
    # Получаем сохраненного получателя из состояния
    data = await state.get_data()
    recipient = data.get('recipient')

    if recipient in persons:
        try:
            await bot.send_message(
                chat_id=persons.get(recipient), 
                text=f"✉Вам пришло сообщение: {message.text}" if recipient != "почему(группа класса)" else f"Кто-то отправил сообщение: {message.text}"
            )

            await state.set_state(Form.waiting_for_recipient)
            await message.answer(
                "Сообщение отправлено! Выберите нового получателя или отправьте еще одно сообщение тому же.", 
                reply_markup=builder.as_markup()
            )
        except Exception as e:
            logging.error(f"Ошибка: {e}")
            await message.answer("Произошла ошибка при отправке сообщения 😢")


@dp.message(F.photo, Form.waiting_for_message)
async def send_photo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    recipient = data.get('recipient')

    if recipient in persons:
        try:
            photo = message.photo[-1]
            await bot.send_photo(chat_id=persons.get(recipient), photo=photo.file_id, caption=f"Вам пришло анонимное фото: {message.caption}" if recipient != "почему(группа класса)" else f"Кто-то отправил фото: : {message.caption}")
            await state.set_state(Form.waiting_for_recipient)
            await message.answer(
                "Сообщение отправлено! Выберите нового получателя или отправьте еще одно сообщение тому же.", 
                reply_markup=builder.as_markup()
            )
        except Exception as e:
            logging.error(f"Ошибка: {e}")
            await message.answer("Произошла ошибка при отправке сообщения 😢")


@dp.message(F.video, Form.waiting_for_message)
async def send_video(message: types.Message, state: FSMContext):
    data = await state.get_data()
    recipient = data.get('recipient')

    if recipient in persons:
        try:
            video = message.video
            await bot.send_video(chat_id=persons.get(recipient), video=video.file_id, caption=f"Вам пришло анонимное видео: {message.caption}" if recipient != "почему(группа класса)" else f"Кто-то отправил видео: {message.caption}")
            await state.set_state(Form.waiting_for_recipient)
            await message.answer(
                "Сообщение отправлено! Выберите нового получателя или отправьте еще одно сообщение тому же.", 
                reply_markup=builder.as_markup()
            )
        except Exception as e:
            logging.error(f"Ошибка: {e}")
            await message.answer("Произошла ошибка при отправке сообщения 😢")


async def main():
    await dp.start_polling(bot)


#Для хостинга
async def health_check(request):
    return web.Response(text="Bot is running!")


async def start_web_server():
    app = web.Application()
    app.router.add_get('/health', health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.create_task(start_web_server())
    loop.run_until_complete(main())