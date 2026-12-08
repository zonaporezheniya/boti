# handlers/payment.py
from aiogram import Router, F
from aiogram.types import Message, PreCheckoutQuery
from db import save_purchase, get_product

router = Router()

@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    # всегда подтверждаем
    await query.answer(ok=True)

@router.message(F.successful_payment)
async def on_successful_payment(message: Message):
    payload = message.successful_payment.invoice_payload  # "product:ID"
    charge_id = message.successful_payment.telegram_payment_charge_id
    product_id = int(payload.split(":")[1])

    await save_purchase(message.from_user.id, product_id, charge_id)

    product = await get_product(product_id)
    await message.answer_video(video=product['video_url'], caption="Оплата прошла! Вот твой курс.")