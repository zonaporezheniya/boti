 # db.py
import asyncpg
import os

pool: asyncpg.Pool = None

async def init_db():
    global pool
    pool = await asyncpg.create_pool(os.getenv("DATABASE_URL"))
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                price INTEGER NOT NULL,
                video_url TEXT NOT NULL,
                thumbnail_url TEXT
            )
        """)
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS purchases (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                product_id INTEGER NOT NULL,
                telegram_payment_charge_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

async def add_product(title, description, price, video_url, thumbnail_url=None):
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO products (title, description, price, video_url, thumbnail_url) VALUES ($1, $2, $3, $4, $5)",
            title, description, price, video_url, thumbnail_url
        )

async def get_products():
    async with pool.acquire() as conn:
        return await conn.fetch("SELECT * FROM products")

async def get_product(product_id):
    async with pool.acquire() as conn:
        return await conn.fetchrow("SELECT * FROM products WHERE id = $1", product_id)

async def delete_product(product_id):
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM products WHERE id = $1", product_id)

async def save_purchase(user_id, product_id, charge_id):
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO purchases (user_id, product_id, telegram_payment_charge_id) VALUES ($1, $2, $3)",
            user_id, product_id, charge_id
        )

async def has_purchased(user_id, product_id):
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id FROM purchases WHERE user_id = $1 AND product_id = $2",
            user_id, product_id
        )
        return row is not None

async def get_stats():
    async with pool.acquire() as conn:
        total = await conn.fetchval("SELECT COUNT(*) FROM purchases")
        users = await conn.fetchval("SELECT COUNT(DISTINCT user_id) FROM purchases")
        return total, users

async def export_products():
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT title, description, price, video_url, thumbnail_url FROM products"
        )
        return [dict(r) for r in rows]

async def import_products(data: list[dict]):
    async with pool.acquire() as conn:
        for p in data:
            exists = await conn.fetchval(
                "SELECT id FROM products WHERE title=$1 AND price=$2",
                p['title'], p['price']
            )
            if not exists:
                await conn.execute(
                    "INSERT INTO products (title, description, price, video_url, thumbnail_url) VALUES ($1,$2,$3,$4,$5)",
                    p['title'], p.get('description'), p['price'], p['video_url'], p.get('thumbnail_url')
                )