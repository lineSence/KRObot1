import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

# Ваши данные: администраторы и магазины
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

def get_token_from_terminal():
    token = input("Введите токен вашего Telegram-бота: ").strip()
    return token

def get_channel_id_from_terminal():
    channel_id = input("Введите ID канала (например, @channel_name или -100...): ").strip()
    return channel_id

async def start_command(message: Message, state: FSMContext):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=admin, callback_data=f"admin_{admin}")]
            for admin in ADMINS_SHOPS.keys()
        ]
    )
    await message.answer("Выберите администратора:", reply_markup=keyboard)
    await state.set_state(Form.waiting_for_admin)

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

async def type_selected(callback_query, state: FSMContext):
    type_key = callback_query.data.split("_")[1]
    type_label = DISCREPANCY_TYPES[type_key]
    await state.update_data(discrepancy_type=type_label)
    await callback_query.message.edit_text(f"Вы выбрали: {type_label}\nТеперь отправьте сообщение:")
    await state.set_state(Form.waiting_for_message)

async def message_received(message: Message, state: FSMContext):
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

    # Отправка в канал
    bot_instance = message.bot
    try:
        await bot_instance.send_message(chat_id=CHANNEL_ID, text=full_message)
        await message.answer("✅ Данные успешно отправлены в канал КРО.")
    except Exception as e:
        await message.answer("❌ Ошибка при отправке в канал.")
        print(e)

    await state.clear()

def setup_handlers(dp: Dispatcher):
    dp.message.register(start_command, CommandStart())
    dp.callback_query.register(admin_selected, F.data.startswith("admin_"))
    dp.callback_query.register(shop_selected, F.data.startswith("shop_"))
    dp.callback_query.register(type_selected, F.data.startswith("type_"))
    dp.message.register(message_received, Form.waiting_for_message)

async def main():
    global CHANNEL_ID
    token = get_token_from_terminal()
    CHANNEL_ID = get_channel_id_from_terminal()

    bot = Bot(token=token)
    dp = Dispatcher()

    setup_handlers(dp)

    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())