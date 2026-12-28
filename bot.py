import asyncio
import os
from datetime import date, timedelta
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

if not TOKEN or not ADMIN_ID:
    raise SystemExit(
        "Задай переменные BOT_TOKEN и ADMIN_ID перед запуском "
        "(set BOT_TOKEN=... и set ADMIN_ID=...)"
    )

ADMIN_ID = int(ADMIN_ID)

SERVICES = {"cut": ("Стрижка", 1000), "beard": ("Борода", 600)}
TIMES = ["10:00", "12:00", "14:00", "16:00", "18:00"]

bot = Bot(TOKEN)
dp = Dispatcher(storage=MemoryStorage())


class Form(StatesGroup):
    name = State()
    phone = State()


def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t, callback_data=d)] for t, d in rows
    ])


@dp.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    rows = [(f"{n} — {p}₽", f"srv:{k}") for k, (n, p) in SERVICES.items()]
    await m.answer("Привет! Выбери услугу:", reply_markup=kb(rows))


@dp.callback_query(F.data.startswith("srv:"))
async def pick_service(c: CallbackQuery, state: FSMContext):
    await state.update_data(service=c.data.split(":")[1])
    days = [date.today() + timedelta(days=i) for i in range(1, 6)]
    rows = [(d.strftime("%d.%m"), f"day:{d.isoformat()}") for d in days]
    await c.message.answer("Выбери день:", reply_markup=kb(rows))
    await c.answer()


@dp.callback_query(F.data.startswith("day:"))
async def pick_day(c: CallbackQuery, state: FSMContext):
    await state.update_data(day=c.data.split(":")[1])
    await c.message.answer(
        "Выбери время:",
        reply_markup=kb([(t, f"time:{t}") for t in TIMES]),
    )
    await c.answer()


@dp.callback_query(F.data.startswith("time:"))
async def pick_time(c: CallbackQuery, state: FSMContext):
    await state.update_data(time=c.data.split(":", 1)[1])
    await state.set_state(Form.name)
    await c.message.answer("Как тебя зовут?")
    await c.answer()


@dp.message(Form.name)
async def get_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text)
    await state.set_state(Form.phone)
    await m.answer("Напиши номер телефона:")


@dp.message(Form.phone)
async def get_phone(m: Message, state: FSMContext):
    d = await state.get_data()
    name, price = SERVICES[d["service"]]
    text = (
        f"Новая запись!\n{name} ({price}₽)\n"
        f"Дата: {d['day']} в {d['time']}\n"
        f"Клиент: {d['name']}\nТелефон: {m.text}"
    )
    await bot.send_message(ADMIN_ID, text)
    await m.answer("Готово, ты записан! Мастер свяжется с тобой.")
    await state.clear()


async def main():
    await dp.start_polling(bot)


asyncio.run(main())
