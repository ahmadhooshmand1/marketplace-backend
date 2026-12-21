import os
import random

from locust import HttpUser, between, task

SEED_PASSWORD = os.getenv("SEED_PASSWORD", "SeedPass123!")
ACTIVE_BOOTH_POOL = int(os.getenv("ACTIVE_BOOTH_POOL", "50"))


class AnalyticsUser(HttpUser):
    wait_time = between(0.2, 0.8)

    def on_start(self) -> None:
        booth_owner_id = random.randint(1, ACTIVE_BOOTH_POOL)
        phone = f"09{100_000_000 + booth_owner_id:09d}"
        self.headers = {}
        resp = self.client.post(
            "/v1/auth/login",
            json={"phone_number": phone, "password": SEED_PASSWORD},
            name="/v1/auth/login",
        )
        if resp.status_code == 200:
            token = resp.json().get("access_token")
            if token:
                self.headers = {"Authorization": f"Bearer {token}"}

    @task(3)
    def platform_stats(self) -> None:
        self.client.get("/v1/analytics/platform", name="/v1/analytics/platform")

    @task(3)
    def booth_sales_stats(self) -> None:
        if not self.headers:
            return
        self.client.get(
            "/v1/analytics/booths/me/sales",
            headers=self.headers,
            name="/v1/analytics/booths/me/sales",
        )
