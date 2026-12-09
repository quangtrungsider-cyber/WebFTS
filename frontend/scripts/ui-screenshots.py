"""Chụp màn hình các trang nền tảng WebFTS ở hai theme (dark/light).

Dùng để lưu ảnh trước/sau khi chỉnh giao diện vào frontend/docs/ui-before|ui-after.
Yêu cầu: server WebFTS đang chạy (mặc định http://localhost:8082) và Playwright
(cài riêng, không phải phụ thuộc của dự án):

    python -m venv shotenv && shotenv/Scripts/pip install playwright
    shotenv/Scripts/python -m playwright install chromium
    shotenv/Scripts/python frontend/scripts/ui-screenshots.py frontend/docs/ui-before

Tài khoản demo mặc định `admin/admin123` (xem WebATM/server/auth_manager.py);
đổi bằng biến môi trường WEBFTS_USER / WEBFTS_PASS.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("WEBFTS_URL", "http://localhost:8082")
USER = os.environ.get("WEBFTS_USER", "admin")
PASS = os.environ.get("WEBFTS_PASS", "admin123")

PAGES = [
    ("login", "/#/login", False),
    ("dashboard", "/#/dashboard", True),
    ("studies", "/#/studies", True),
    ("scenarios", "/#/scenarios", True),
    ("aixm-manager", "/#/aixm-manager", True),
    ("kpi-reports", "/#/kpi-reports", True),
    ("replay", "/#/replay", True),
    ("simulations", "/#/simulations", True),
    ("monte-carlo", "/#/monte-carlo", True),
    ("evidence", "/#/evidence", True),
    ("maturity-gate", "/#/maturity-gate", True),
    ("settings", "/#/settings", True),
    ("airports", "/#/scenarios/airports", True),
    ("sectors", "/#/scenarios/sectors", True),
    ("waypoints", "/#/scenarios/waypoints", True),
    ("bada", "/#/scenarios/bada", True),
    ("atwi-workload", "/#/kpi-reports/atwi-workload", True),
]


def login():
    req = urllib.request.Request(
        f"{BASE}/api/auth/login",
        data=json.dumps({"username": USER, "password": PASS, "rememberMe": True}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as res:
        return json.load(res)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "frontend/docs/ui-after")
    only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
    out.mkdir(parents=True, exist_ok=True)
    auth = login()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for theme in ("dark", "light"):
            for name, path, needs_auth in PAGES:
                if only and name not in only:
                    continue
                ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
                storage = {"webfts.theme": theme, "webfts.language": "vi"}
                if needs_auth:
                    storage["webfts.auth.token"] = auth["token"]
                    storage["webfts.auth.user"] = json.dumps(auth["user"])
                ctx.add_init_script(
                    "(() => {const s = %s; for (const k in s) localStorage.setItem(k, s[k]);})();"
                    % json.dumps(storage)
                )
                page = ctx.new_page()
                page.goto(f"{BASE}{path}", wait_until="networkidle")
                page.wait_for_timeout(1200)
                target = out / f"{name}-{theme}.png"
                page.screenshot(path=str(target), full_page=False)
                print("saved", target)
                ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
