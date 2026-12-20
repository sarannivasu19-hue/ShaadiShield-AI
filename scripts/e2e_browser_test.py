"""Real Chromium browser E2E test suite for ShaadiShield AI using Playwright."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = "http://localhost:5174"
RESULTS: list[dict] = []


def record(name: str, passed: bool, detail: str = ""):
    RESULTS.append({"test": name, "status": "PASSED" if passed else "FAILED", "detail": detail})
    print(f"[{'PASS' if passed else 'FAIL'}] {name} -- {detail}")
    if not passed:
        raise AssertionError(f"{name} failed: {detail}")


def run_e2e():
    console_errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

        # 1. Landing Page (Desktop + Mobile)
        page.goto(BASE_URL, wait_until="networkidle")
        assert "ShaadiShield AI" in page.content()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator("text=Organizer Login").is_visible()
        page.set_viewport_size({"width": 1280, "height": 800})
        record("Landing Page & Responsive Layout", True, "Rendered cleanly at 1280x800 and 390x844")

        # 2. Organizer Login
        page.click("text=Organizer Login")
        page.wait_for_url("**/organizer/login")
        page.fill('input[placeholder="Enter email or username"]', "organizer@shaadishield.com")
        page.fill('input[type="password"]', "Demo@12345")
        page.click('button[type="submit"]')
        page.wait_for_url("**/organizer")
        page.wait_for_selector("text=Total Invitations")
        record("Organizer Login & Overview Load", True, "Logged in and loaded live dashboard metrics")

        # 3. Create Event & Edit Wedding Info
        page.click("text=Event Management")
        page.click("text=Create Wedding Event")
        page.fill('input[placeholder*="Event Name"]', "Playwright E2E Wedding")
        page.fill('input[placeholder*="Venue Name"]', "Emerald Winter Lawn")
        page.fill('input[placeholder*="Venue Address"]', "100 Hill Road, Ooty")
        page.fill('input[placeholder*="Bride Name"]', "Meera")
        page.fill('input[placeholder*="Groom Name"]', "Rohan")
        page.click("text=Create Event & Generate QR")
        page.locator('h3:has-text("Playwright E2E Wedding")').last.wait_for(state="visible")
        record("Event Creation", True, "Created Playwright E2E Wedding")

        # 4. QR Code Generation
        page.click("text=QR Registration")
        qr_img = page.locator('img[alt="Event QR Code"]')
        qr_img.wait_for(state="visible")
        reg_url = page.locator("div.font-mono.text-xs.break-all").inner_text().strip()
        assert "/register/" in reg_url and "?token=" in reg_url
        record("QR Code Generation", True, f"QR rendered; registration URL={reg_url}")

        # 5. Weather Integration (Ooty, Chennai, Jaipur + Invalid City)
        page.click("text=Weather Alerts")
        city_input = page.locator('input[placeholder*="City for Live Open-Meteo"]')
        for city in ("Ooty", "Chennai", "Jaipur"):
            city_input.fill(city)
            page.click("text=Live Open-Meteo")
            page.wait_for_selector(f"text=Live Open-Meteo weather loaded", timeout=15000)
        assert page.locator("text=AWS SAM WinterAdvisoryFunction").is_visible()
        city_input.fill("XyzInvalidCity99999")
        page.click("text=Live Open-Meteo")
        page.wait_for_selector("text=not found", timeout=10000)
        record("Weather Live Open-Meteo (Ooty, Chennai, Jaipur + Invalid)", True, "All 3 cities + invalid city error verified")

        # 6. Beyond the Celebration (Organizer creates Thank You + Winter Recommendation)
        page.click("text=Thank You & Guest Appreciation")
        page.wait_for_selector("text=Winter Experience Recommendations")
        page.fill('input[placeholder="Place Name *"]', "Sunset Ridge (E2E Demo)")
        page.fill('input[placeholder="Google Maps Link (https://maps.google.com/...)"]', "https://maps.google.com/?q=11.41,76.69")
        page.click("text=Add Recommendation")
        page.wait_for_selector("text=Sunset Ridge (E2E Demo)")
        record("Beyond the Celebration - Add Winter Recommendation", True, "Added Sunset Ridge (E2E Demo)")

        # 7. Guest QR Registration & Duplicate Prevention
        guest_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        gpage = guest_ctx.new_page()
        gpage.goto(reg_url, wait_until="networkidle")
        gpage.fill('input[placeholder*="Arun Kumar"]', "Playwright Guest")
        gpage.fill('input[placeholder*="9876543210"]', "9876543218")
        gpage.click('button[type="submit"]')
        gpage.wait_for_url("**/guest")
        gpage.wait_for_selector("text=Welcome, Playwright Guest!")
        record("Guest QR Registration & Seat Assignment", True, "Guest registered & redirected to /guest")

        # Organizer sends Thank You message now that guest is registered
        page.click("text=Load Sample Message")
        page.click("text=Send Now")
        page.wait_for_selector("text=Thank-you message sent to selected guests!")
        record("Beyond the Celebration - Send Thank You Message", True, "Thank-you message sent to Playwright Guest")

        # Duplicate registration check
        gpage.goto(reg_url, wait_until="networkidle")
        gpage.fill('input[placeholder*="Arun Kumar"]', "Playwright Guest Dup")
        gpage.fill('input[placeholder*="9876543210"]', "9876543218")
        gpage.click('button[type="submit"]')
        gpage.wait_for_selector("text=already exists", timeout=8000)
        record("Duplicate Guest Registration Prevention", True, "Duplicate mobile rejected in UI")

        # Guest Dashboard -> Thank You & Explore Nearby
        gpage.goto(f"{BASE_URL}/guest", wait_until="networkidle")
        gpage.click("text=Thank You & Explore Nearby")
        gpage.wait_for_selector("text=Sunset Ridge (E2E Demo)")
        gpage.wait_for_selector("text=Thank You for Celebrating With Us")
        assert gpage.locator("text=Open Map Directions").is_visible()
        record("Guest Beyond the Celebration Visibility", True, "Thank-you message + winter recommendation + map directions visible")
        guest_ctx.close()

        # 8. Organizer Announcement + Guest Management + Delete Test Event
        page.click("text=Communication Center")
        page.click("text=Broadcast to All Guests")
        page.wait_for_selector("text=Broadcast sent to 1 confirmed guest(s)")
        record("Organizer Announcement Broadcast", True, "Broadcast sent to 1 confirmed guest")

        page.click("text=Guest Management")
        page.wait_for_selector("text=Playwright Guest")
        record("Organizer Guest Management", True, "Registered guest visible in Organizer table")

        page.click("text=Event Management")
        page.on("dialog", lambda dialog: dialog.accept())
        delete_btns = page.locator("text=Delete Event")
        delete_btns.last.click()
        page.wait_for_selector("text=deleted", timeout=8000)
        record("Organizer Event Deletion", True, "Temporary E2E event deleted cleanly")

        # 9. Role Restriction: Organizer cannot view /admin
        page.wait_for_timeout(300)
        page.goto(f"{BASE_URL}/admin", wait_until="networkidle")
        page.wait_for_selector("text=Platform Administrator access only", timeout=15000)
        record("Admin RBAC Restriction for Organizer", True, "Organizer blocked from /admin")

        # 10. Sign Out & Admin Login
        page.click("text=Sign Out")
        page.wait_for_url("**/organizer/login")
        page.fill('input[placeholder="Enter email or username"]', "admin@shaadishield.com")
        page.fill('input[type="password"]', "Admin@12345")
        page.click('button[type="submit"]')
        page.wait_for_url("**/admin", timeout=10000)
        page.wait_for_selector("text=AWS Adapter & Infrastructure Status")
        local_badges = page.locator("text=LOCAL MODE").count()
        assert local_badges == 7, f"Expected 7 LOCAL MODE badges, got {local_badges}"
        record("Admin Dashboard & Truthful AWS Status", True, f"7/7 AWS adapters show LOCAL MODE")

        browser.close()
        return console_errors


if __name__ == "__main__":
    errs = run_e2e()
    print(json.dumps({"results": RESULTS, "console_errors": errs}, indent=2))
