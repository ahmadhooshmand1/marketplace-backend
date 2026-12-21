import argparse
import random
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg
from faker import Faker

from src.config import settings
from src.utils.security import hash_password

DEFAULT_SEED_PASSWORD = "SeedPass123!"

PRESETS = {
    "empty": {
        "users": 0,
        "addresses": 0,
        "booths": 0,
        "products": 0,
        "reviews": 0,
        "orders": 0,
        "coupons": 0,
    },
    "150k": {
        "users": 50_000,
        "addresses": 75_000,
        "booths": 10_000,
        "products": 150_000,
        "reviews": 300_000,
        "orders": 100_000,
        "coupons": 500,
    },
    "1m": {
        "users": 100_000,
        "addresses": 150_000,
        "booths": 20_000,
        "products": 1_000_000,
        "reviews": 500_000,
        "orders": 200_000,
        "coupons": 1_000,
    },
    "3m": {
        "users": 100_000,
        "addresses": 150_000,
        "booths": 30_000,
        "products": 3_000_000,
        "reviews": 500_000,
        "orders": 300_000,
        "coupons": 1_500,
    },
}

CITIES = [
    ("تهران", "تهران", "tehran"),
    ("قم", "قم", "qom"),
    ("فارس", "شیراز", "shiraz"),
    ("اصفهان", "اصفهان", "isfahan"),
    ("خراسان رضوی", "مشهد", "mashhad"),
    ("آذربایجان شرقی", "تبریز", "tabriz"),
    ("گیلان", "رشت", "rasht"),
    ("یزد", "یزد", "yazd"),
    ("کرمان", "کرمان", "kerman"),
    ("خوزستان", "اهواز", "ahvaz"),
]

BOOTH_PREFIXES = [
    "غرفه",
    "حجره",
    "فروشگاه",
    "کارگاه",
    "سرای",
    "تولیدی",
    "بازارچه",
]

BOOTH_THEMES = [
    "سوغات",
    "محصولات ارگانیک",
    "خشکبار",
    "صنایع دستی",
    "عطاری",
    "شیرینی سنتی",
    "ادویه و چاشنی",
    "عسل و لبنیات",
]

PRODUCT_NAMES = [
    "عسل طبیعی کوهستان",
    "زعفران سرگل قائنات",
    "پسته اکبری رفسنجان",
    "سوهان لقمه کره ای",
    "گز پسته ای اصفهان",
    "چای سرگل لاهیجان",
    "روغن زیتون فرابکر",
    "خرما مضافتی بم",
    "گلاب دو آتیشه کاشان",
    "بادام مامایی",
    "گردو تویسرکان",
    "رب انار محلی",
    "زیره سیاه کرمان",
    "هل سبز ممتاز",
    "انجیر خشک استهبان",
    "کشمش آفتابی",
    "شیره انگور خانگی",
    "ارده کنجد اردکان",
    "سماق قرمز تبریز",
    "برنج هاشمی گیلان",
]

PRODUCT_ADJECTIVES = [
    "ممتاز",
    "درجه یک",
    "ارگانیک",
    "خانگی",
    "سنتی",
    "تازه",
    "اعلا",
    "محلی",
]

PRODUCT_WEIGHTS = [
    "۲۵۰ گرمی",
    "۵۰۰ گرمی",
    "یک کیلویی",
    "بسته اقتصادی",
    "بسته کادویی",
]

REVIEW_COMMENTS = [
    "کیفیتش عالی بود و خیلی سریع رسید.",
    "بسته بندی مرتب و طعم واقعی داشت، راضی ام.",
    "نسبت به قیمتش می ارزید.",
    "ارسال کمی دیر بود ولی خود محصول خوب بود.",
    "دقیقا مطابق توضیحات غرفه بود، دوباره سفارش میدم.",
    "خوب بود ولی بسته بندی میتونست بهتر باشه.",
    "خیلی تازه و خوش طعم بود، ممنون از غرفه دار.",
    "معمولی بود، انتظار کیفیت بالاتری داشتم.",
]

RATINGS_POOL = [1] * 5 + [2] * 8 + [3] * 15 + [4] * 32 + [5] * 40
ORDER_STATUSES = ["paid"] * 25 + ["processing"] * 15 + ["shipped"] * 20 + ["delivered"] * 35 + ["cancelled"] * 5
PAYMENT_METHODS = ["wallet"] * 65 + ["online"] * 35


def seed(preset_name: str) -> None:
    cfg = PRESETS[preset_name]
    num_users = cfg["users"]
    num_addresses = cfg["addresses"]
    num_booths = cfg["booths"]
    num_products = cfg["products"]
    num_reviews = cfg["reviews"]
    num_orders = cfg["orders"]
    num_coupons = cfg["coupons"]

    start_time = time.perf_counter()
    random.seed(42)
    choice = random.choice
    randint = random.randint
    now = datetime.now()
    num_order_items = 0

    with psycopg.connect(settings.database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                TRUNCATE TABLE
                    wallet_transactions,
                    wallets,
                    order_items,
                    orders,
                    cart_items,
                    carts,
                    coupons,
                    refresh_tokens,
                    product_reviews,
                    products,
                    booths,
                    user_addresses,
                    users
                RESTART IDENTITY CASCADE
                """
            )

            if num_users > 0:
                password_hash = hash_password(DEFAULT_SEED_PASSWORD)
                fake = Faker("fa_IR")
                Faker.seed(42)
                names_pool = [fake.name()[:100] for _ in range(1000)]
                streets_pool = [" ".join(fake.address().split()) for _ in range(500)]
                timestamps_year = [
                    now - timedelta(seconds=randint(0, 31_536_000)) for _ in range(2000)
                ]
                timestamps_half_year = [
                    now - timedelta(seconds=randint(0, 15_552_000)) for _ in range(2000)
                ]
                products_pool = [
                    (
                        f"{name} {adj} {weight}",
                        f"{name} {adj} {weight} تهیه شده از بهترین مواد اولیه.",
                    )
                    for name in PRODUCT_NAMES
                    for adj in PRODUCT_ADJECTIVES
                    for weight in PRODUCT_WEIGHTS
                ]
                prices_pool = [p * 1000 for p in range(20, 5001)]
                product_prices = [0] * (num_products + 1)

                with cur.copy(
                    "COPY users (id, full_name, phone_number, email, password_hash, created_at) FROM STDIN"
                ) as copy:
                    for i in range(1, num_users + 1):
                        copy.write_row(
                            (
                                i,
                                choice(names_pool),
                                f"09{100_000_000 + i:09d}",
                                f"user{i}@example.com",
                                password_hash,
                                choice(timestamps_year),
                            )
                        )

                with cur.copy(
                    "COPY user_addresses (id, user_id, recipient_name, phone_number, province, city, address_line, plaque, created_at) FROM STDIN"
                ) as copy:
                    for i in range(1, num_addresses + 1):
                        user_id = i if i <= num_users else randint(1, num_users)
                        province, city, _ = choice(CITIES)
                        copy.write_row(
                            (
                                i,
                                user_id,
                                choice(names_pool),
                                f"09{100_000_000 + user_id:09d}",
                                province,
                                city,
                                choice(streets_pool),
                                str(randint(1, 250)),
                                choice(timestamps_year),
                            )
                        )

                with cur.copy(
                    "COPY booths (id, user_id, name, slug, city, description, created_at) FROM STDIN"
                ) as copy:
                    for i in range(1, num_booths + 1):
                        _, city, city_slug = choice(CITIES)
                        theme = choice(BOOTH_THEMES)
                        name = f"{choice(BOOTH_PREFIXES)} {theme} {city}"[:150]
                        slug = f"{city_slug}-booth-{i}"
                        description = f"عرضه مستقیم {theme} در شهر {city} با تضمین کیفیت."
                        copy.write_row(
                            (i, i, name, slug, city, description, choice(timestamps_year))
                        )

                with cur.copy(
                    "COPY products (id, booth_id, title, description, price, stock, lead_time_days, created_at) FROM STDIN"
                ) as copy:
                    for i in range(1, num_products + 1):
                        booth_id = i if i <= num_booths else randint(1, num_booths)
                        title, description = choice(products_pool)
                        price = choice(prices_pool)
                        product_prices[i] = price
                        copy.write_row(
                            (
                                i,
                                booth_id,
                                title,
                                description,
                                price,
                                randint(5, 100),
                                randint(1, 7),
                                choice(timestamps_year),
                            )
                        )

                with cur.copy(
                    "COPY product_reviews (id, user_id, product_id, rating, comment, created_at) FROM STDIN"
                ) as copy:
                    for i in range(1, num_reviews + 1):
                        copy.write_row(
                            (
                                i,
                                randint(1, num_users),
                                randint(1, num_products),
                                choice(RATINGS_POOL),
                                choice(REVIEW_COMMENTS),
                                choice(timestamps_half_year),
                            )
                        )

                with cur.copy(
                    "COPY wallets (id, user_id, balance, updated_at) FROM STDIN"
                ) as copy:
                    for i in range(1, num_users + 1):
                        copy.write_row(
                            (i, i, randint(500, 20_000) * 1000, choice(timestamps_half_year))
                        )

                with cur.copy(
                    "COPY coupons (id, booth_id, code, discount_amount, min_order_amount, created_at) FROM STDIN"
                ) as copy:
                    for i in range(1, num_coupons + 1):
                        booth_id = i if i <= num_booths else randint(1, num_booths)
                        discount = randint(20, 300) * 1000
                        min_amount = discount * 3
                        copy.write_row(
                            (i, booth_id, f"SEED{i:05d}", discount, min_amount, choice(timestamps_half_year))
                        )

                order_items_rows: list[tuple[int, int, int, int, int]] = []
                next_item_id = 1

                with cur.copy(
                    "COPY orders (id, user_id, address_id, items_total, discount_amount, shipping_fee, service_fee, final_amount, payment_method, status, created_at) FROM STDIN"
                ) as copy:
                    for order_id in range(1, num_orders + 1):
                        user_id = order_id if order_id <= num_users else randint(1, num_users)
                        address_id = user_id
                        item_count = randint(1, 3)
                        items_total = 0
                        picked_products: set[int] = set()
                        for _ in range(item_count):
                            product_id = randint(1, num_products)
                            while product_id in picked_products:
                                product_id = randint(1, num_products)
                            picked_products.add(product_id)
                            qty = randint(1, 3)
                            unit_price = product_prices[product_id]
                            items_total += unit_price * qty
                            order_items_rows.append(
                                (next_item_id, order_id, product_id, qty, unit_price)
                            )
                            next_item_id += 1

                        discount_amount = 50_000 if (order_id % 5 == 0 and items_total >= 300_000) else 0
                        shipping_fee = 0 if items_total >= 1_000_000 else 50_000
                        service_fee = int(items_total * 0.02)
                        final_amount = max(0, items_total - discount_amount + shipping_fee + service_fee)
                        copy.write_row(
                            (
                                order_id,
                                user_id,
                                address_id,
                                items_total,
                                discount_amount,
                                shipping_fee,
                                service_fee,
                                final_amount,
                                choice(PAYMENT_METHODS),
                                choice(ORDER_STATUSES),
                                choice(timestamps_half_year),
                            )
                        )

                num_order_items = len(order_items_rows)
                with cur.copy(
                    "COPY order_items (id, order_id, product_id, quantity, price_at_purchase) FROM STDIN"
                ) as copy:
                    for row in order_items_rows:
                        copy.write_row(row)

                for table in (
                    "users",
                    "user_addresses",
                    "booths",
                    "products",
                    "product_reviews",
                    "wallets",
                    "wallet_transactions",
                    "coupons",
                    "carts",
                    "cart_items",
                    "orders",
                    "order_items",
                ):
                    cur.execute(
                        f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), COALESCE((SELECT MAX(id) FROM {table}), 1))"
                    )

        conn.commit()

        with conn.cursor() as cur:
            cur.execute("ANALYZE")
            cur.execute("SELECT pg_size_pretty(pg_database_size(current_database()))")
            db_size = cur.fetchone()[0]
        conn.commit()

    elapsed = time.perf_counter() - start_time
    total_rows = (
        num_users
        + num_addresses
        + num_booths
        + num_products
        + num_reviews
        + num_users
        + num_coupons
        + num_orders
        + num_order_items
    )
    print(
        f"[{preset_name}] Seeded {total_rows:,} total rows "
        f"({num_products:,} products, {num_orders:,} orders, {num_order_items:,} order_items) "
        f"in {elapsed:.2f}s | DB size: {db_size}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed marketplace database")
    parser.add_argument(
        "preset",
        nargs="?",
        default="150k",
        choices=list(PRESETS.keys()),
        help="Dataset size preset: empty, 150k, 1m, 3m",
    )
    args = parser.parse_args()
    seed(args.preset)
