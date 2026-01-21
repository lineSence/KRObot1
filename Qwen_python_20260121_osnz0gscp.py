import os
from flask import Flask, request
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import Router

# Ваши данные
ADMINS_SHOPS = {
    "Админ 1": ["Магазин A", "Магазин B"],
    "Админ 2": ["Магазин C", "Магазин D"],
}

DISCREPANCY_TYPES = {
    "shortage": "Недовоз",
    "overpack": "Перетарка"
}

class Form(StatesGroup):
    waiting_for_admin = State()
    waiting_for_shop = State()
    waiting_for_type = State()
    waiting_for_message = State()

TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID")

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
router = Router()

@router.message(CommandStart())
async def start_command(message: types.Message, state: FSMContext):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=admin, callback_data=f"admin_{admin}")]
            for admin in ADMINS_SHOPS.keys()
        ]
    )
    await message.answer("Выберите администратора:", reply_markup=keyboard)
    await state.set_state(Form.waiting_for_admin)

@router.callback_query(lambda c: c.data.startswith("admin_"))
async def admin_selected(callback_query, state: FSMContext):
    admin_name = callback_query.data.split("_", 1)[1]
    shops = ADMINS_SHOPS[admin_name]
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=shop, callback_data=f"shop_{shop}")]
            for shop in shops
        ]
    )
    await callback_query.message.edit_text(f"Вы выбрали {admin_name}. Теперь выберите магазин:", reply_markup=keyboard)
    await state.update_data(admin=admin_name)
    await state.set_state(Form.waiting_for_shop)

@router.callback_query(lambda c: c.data.startswith("shop_"))
async def shop_selected(callback_query, state: FSMContext):
    shop_name = callback_query.data.split("_", 1)[1]
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Недовоз", callback_data="type_shortage")],
            [InlineKeyboardButton(text="Перетарка", callback_data="type_overpack")]
        ]
    )
    await callback_query.message.edit_text(f"Вы выбрали магазин {shop_name}. Выберите тип расхождения:", reply_markup=keyboard)
    await state.update_data(shop=shop_name)
    await state.set_state(Form.waiting_for_type)

@router.callback_query(lambda c: c.data.startswith("type_"))
async def type_selected(callback_query, state: FSMContext):
    type_key = callback_query.data.split("_")[1]
    type_label = DISCREPANCY_TYPES[type_key]
    await state.update_data(discrepancy_type=type_label)
    await callback_query.message.edit_text(f"Вы выбрали: {type_label}\nТеперь отправьте сообщение:")
    await state.set_state(Form.waiting_for_message)

@router.message(Form.waiting_for_message)
async def message_received(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    admin = user_data['admin']
    shop = user_data['shop']
    dtype = user_data['discrepancy_type']

    full_message = f"""
📦 Найдено расхождение по ревизии!

Администратор: {admin}
Магазин: {shop}
Тип: {dtype}
Сообщение: {message.text}
Продавец: @{message.from_user.username or message.from_user.id}
"""

    try:
        await bot.send_message(chat_id=CHANNEL_ID, text=full_message)
        await message.answer("✅ Данные успешно отправлены в канал КРО.")
    except Exception as e:
        await message.answer("❌ Ошибка при отправке в канал.")
        print(e)

    await state.clear()

dp.include_router(router)

app = Flask(__name__)

@app.route('/webhook', methods=['POST'])
def webhook():
    update = types.Update(**request.json)
    dp.process_update(update)
    return {"status": "ok"}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5000)))