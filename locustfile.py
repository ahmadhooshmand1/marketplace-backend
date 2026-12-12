import os
import random

from locust import HttpUser, between, task

PRESET_LIMITS = {
    "empty": (200, 100, 100),
    "150k": (50_000, 10_000, 150_000),
    "1m": (100_000, 20_000, 1_000_000),
    "3m": (100_000, 30_000, 3_000_000),
}

LOAD_PRESET = os.getenv("LOAD_PRESET", "150k")
IS_EMPTY = LOAD_PRESET == "empty"
NUM_USERS, NUM_BOOTHS, NUM_PRODUCTS = PRESET_LIMITS[LOAD_PRESET]

CITIES = [
    "تهران",
    "قم",
    "شیراز",
    "اصفهان",
    "مشهد",
    "تبریز",
    "رشت",
    "یزد",
    "کرمان",
    "اهواز",
]

COMMENTS = [
    "کیفیت خوبی داشت و به موقع رسید.",
    "بسته بندی مرتب بود، راضی ام.",
    "نسبت به قیمتش می ارزید.",
    "مطابق توضیحات غرفه بود.",
]


class MarketplaceUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self) -> None:
        user_id = random.randint(1, NUM_USERS)
        phone = f"09{100_000_000 + user_id:09d}"
        self.headers = {}
        self.slugs = []

        resp = self.client.post(
            "/v1/auth/login",
            json={"phone_number": phone},
            name="/v1/auth/login",
        )
        if resp.status_code == 200:
            token = resp.json().get("access_token")
            if token:
                self.headers = {"Authorization": f"Bearer {token}"}

    @task(5)
    def list_products(self) -> None:
        min_price = random.randint(50, 1500) * 1000
        max_price = min_price + random.randint(500, 2500) * 1000
        offset = random.randint(0, 500)
        self.client.get(
            "/v1/products",
            params={
                "min_price": min_price,
                "max_price": max_price,
                "limit": 20,
                "offset": offset,
            },
            name="/v1/products?price_filter",
        )

    @task(4)
    def get_product(self) -> None:
        product_id = random.randint(1, NUM_PRODUCTS)
        with self.client.get(
            f"/v1/products/{product_id}",
            name="/v1/products/[id]",
            catch_response=True,
        ) as resp:
            if IS_EMPTY and resp.status_code == 404:
                resp.success()

    @task(4)
    def list_booths(self) -> None:
        city = random.choice(CITIES)
        offset = random.randint(0, 400)
        resp = self.client.get(
            "/v1/booths",
            params={"city": city, "limit": 20, "offset": offset},
            name="/v1/booths?city",
        )
        if resp.status_code == 200:
            items = resp.json()
            if items:
                self.slugs = [item["slug"] for item in items if "slug" in item]

    @task(3)
    def get_booth_by_slug(self) -> None:
        if not self.slugs:
            self.list_booths()
            return
        slug = random.choice(self.slugs)
        self.client.get(
            f"/v1/booths/{slug}",
            name="/v1/booths/[slug]",
        )

    @task(3)
    def list_booth_products(self) -> None:
        booth_id = random.randint(1, NUM_BOOTHS)
        with self.client.get(
            f"/v1/booths/{booth_id}/products",
            params={"limit": 20, "offset": 0},
            name="/v1/booths/[id]/products",
            catch_response=True,
        ) as resp:
            if IS_EMPTY and resp.status_code == 404:
                resp.success()

    @task(3)
    def list_product_reviews(self) -> None:
        product_id = random.randint(1, NUM_PRODUCTS)
        with self.client.get(
            f"/v1/products/{product_id}/reviews",
            params={"limit": 20, "offset": 0},
            name="/v1/products/[id]/reviews",
            catch_response=True,
        ) as resp:
            if IS_EMPTY and resp.status_code == 404:
                resp.success()

    @task(2)
    def get_profile_and_addresses(self) -> None:
        if not self.headers:
            return
        self.client.get("/v1/users/me", headers=self.headers, name="/v1/users/me")
        self.client.get(
            "/v1/users/me/addresses",
            headers=self.headers,
            name="/v1/users/me/addresses",
        )

    @task(1)
    def create_review(self) -> None:
        if not self.headers:
            return
        product_id = random.randint(1, NUM_PRODUCTS)
        with self.client.post(
            f"/v1/products/{product_id}/reviews",
            json={
                "rating": random.randint(1, 5),
                "comment": random.choice(COMMENTS),
            },
            headers=self.headers,
            name="/v1/products/[id]/reviews [POST]",
            catch_response=True,
        ) as resp:
            if IS_EMPTY and resp.status_code == 404:
                resp.success()