from config import ADMIN_IDS
from db import get_products, get_product, has_purchased, save_purchase

# handlers/user.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice
from aiogram.filters import CommandStart
from db import get_products, get_product, has_purchased

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Каталог обучающих видео.\nВыбери интересующий курс:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📚 Каталог", callback_data="catalog")]
        ])
    )

@router.callback_query(F.data == "catalog")
async def show_catalog(callback: CallbackQuery):
    products = await get_products()
    if not products:
        await callback.answer("Каталог пуст.", show_alert=True)
        return

    buttons = [
        [InlineKeyboardButton(text=f"{p['title']} — {p['price']} ⭐", callback_data=f"product:{p['id']}")]
        for p in products
    ]
    await callback.message.edit_text(
        "Доступные курсы:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("product:"))
async def show_product(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    product = await get_product(product_id)
    if not product:
        await callback.answer("Товар не найден.", show_alert=True)
        return

    already = await has_purchased(callback.from_user.id, product_id)
    
    if already:
        buttons = [[InlineKeyboardButton(text="▶️ Смотреть", callback_data=f"watch:{product_id}")]]
    else:
        buttons = [[InlineKeyboardButton(text=f"Купить за {product['price']} ⭐", callback_data=f"buy:{product_id}")]]
    
    buttons.append([InlineKeyboardButton(text="← Назад", callback_data="catalog")])

    text = f"**{product['title']}**\n\n{product['description'] or ''}\n\nЦена: {product['price']} ⭐"
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("watch:"))
async def watch_video(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    if not await has_purchased(callback.from_user.id, product_id):
        await callback.answer("Сначала купи курс.", show_alert=True)
        return
    product = await get_product(product_id)
    await callback.message.answer_video(video=product['video_url'])
    await callback.answer()

@router.callback_query(F.data.startswith("buy:"))
async def buy_product(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    if callback.from_user.id in ADMIN_IDS: 
        await save_purchase(callback.from_user.id, product_id, "test")
        await callback.message.answer_video(video=product['video_url'], caption="Тест.")
        await callback.answer()
        return
    product = await get_product(product_id)
    if not product:
        await callback.answer("Товар не найден.", show_alert=True)
        return

    await callback.message.answer_invoice(
        title=product['title'],
        description=product['description'] or product['title'],
        payload=f"product:{product_id}",
        currency="XTR",  # Telegram Stars
        prices=[LabeledPrice(label=product['title'], amount=product['price'])],
        provider_token="",  # пустой для Stars
    )
    await callback.answer()