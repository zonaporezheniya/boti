# handlers/admin.py

import json
import io
from aiogram.types import BufferedInputFile
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import ADMIN_IDS
from db import add_product, get_products, delete_product, get_stats

router = Router()

class AddProduct(StatesGroup):
    title = State()
    description = State()
    price = State()
    video_url = State()

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

@router.message(Command("admin"))
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer(
        "Админ-панель:\n"
        "/add — добавить товар\n"
        "/list — список товаров\n"
        "/del <id> — удалить товар\n"
        "/stats — статистика"
    )

@router.message(Command("add"))
async def cmd_add(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(AddProduct.title)
    await message.answer("Название курса:")

@router.message(AddProduct.title)
async def add_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(AddProduct.description)
    await message.answer("Описание (или '-' чтобы пропустить):")

@router.message(AddProduct.description)
async def add_description(message: Message, state: FSMContext):
    desc = None if message.text == "-" else message.text
    await state.update_data(description=desc)
    await state.set_state(AddProduct.price)
    await message.answer("Цена в звёздах (целое число):")

@router.message(AddProduct.price)
async def add_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Только цифры.")
        return
    await state.update_data(price=int(message.text))
    await state.set_state(AddProduct.video_url)
    await message.answer("Ссылка на видео (t.me/... или любая):")

@router.message(AddProduct.video_url)
async def add_video_url(message: Message, state: FSMContext):
    data = await state.get_data()
    await add_product(data['title'], data['description'], data['price'], message.text)
    await state.clear()
    await message.answer(f"Товар добавлен: {data['title']} за {data['price']} ⭐")

@router.message(Command("list"))
async def cmd_list(message: Message):
    if not is_admin(message.from_user.id):
        return
    products = await get_products()
    if not products:
        await message.answer("Каталог пуст.")
        return
    text = "\n".join([f"ID {p['id']}: {p['title']} — {p['price']} ⭐" for p in products])
    await message.answer(text)

@router.message(Command("del"))
async def cmd_del(message: Message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Использование: /del <id>")
        return
    await delete_product(int(parts[1]))
    await message.answer(f"Товар {parts[1]} удалён.")

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    if not is_admin(message.from_user.id):
        return
    total, users = await get_stats()
    await message.answer(f"Продаж: {total}\nУникальных покупателей: {users}")

@router.message(F.video)
async def get_file_id(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer(f"`{message.video.file_id}`", parse_mode="Markdown")

@router.message(Command("backup"))
async def cmd_backup(message: Message):
    if not is_admin(message.from_user.id):
        return
    from db import export_products
    products = await export_products()
    if not products:
        await message.answer("Каталог пуст.")
        return
    raw = json.dumps(products, ensure_ascii=False, indent=2).encode("utf-8")
    file = BufferedInputFile(raw, filename="backup.json")
    await message.answer_document(
        document=file,
        caption=f"Бэкап: {len(products)} товаров. Сохрани этот файл!"
    )

@router.message(Command("restore"))
async def cmd_restore(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Пришли JSON-файл бэкапа следующим сообщением.")

@router.message(F.document)
async def handle_restore_file(message: Message):
    if not is_admin(message.from_user.id):
        return
    if not message.document.file_name.endswith(".json"):
        return
    file = await message.bot.get_file(message.document.file_id)
    buf = io.BytesIO()
    await message.bot.download_file(file.file_path, buf)
    buf.seek(0)
    try:
        data = json.loads(buf.read().decode("utf-8"))
    except Exception:
        await message.answer("Файл повреждён.")
        return
    from db import import_products
    await import_products(data)
    await message.answer(f"Восстановлено: {len(data)} товаров.")