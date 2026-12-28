"""
Browser smoke test for the SGBS dashboard and website widget (Playwright + Chromium).

Usage:  python3 scripts/e2e/smoke.py BASE_URL EMAIL TEMP_PASSWORD
Run via scripts/e2e/run.sh, which starts a server on the automated-test database and creates a
throw-away super admin. Never run against a live database.
Writes screenshots to reports/e2e/ and a JSON summary to reports/e2e-results.json.
"""
import json
import os
import re
import secrets
import sys
import time

from playwright.sync_api import expect, sync_playwright

BASE, EMAIL, TEMP_PW = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "reports")
SHOTS = os.path.join(OUT, "e2e")
os.makedirs(SHOTS, exist_ok=True)
SAMPLE = os.path.join(os.path.dirname(__file__), "..", "..", "samples", "sample-enquiries.csv")

results = []
console_errors = []
api_failures = []


def check(name, fn):
    t = time.time()
    try:
        fn()
        results.append({"name": name, "status": "passed", "ms": int((time.time() - t) * 1000)})
        print(f"  PASS  {name}")
    except Exception as e:  # noqa: BLE001 – report every failure, keep going
        msg = " | ".join(l.strip() for l in str(e).splitlines()[:6])[:600]
        results.append({"name": name, "status": "failed", "error": msg})
        print(f"  FAIL  {name}: {msg}")
        try:  # keep one failure from cascading: capture it, then close any open drawer/modal
            page.screenshot(path=os.path.join(SHOTS, f"FAIL-{len(results):02d}.png"))
            page.keyboard.press("Escape")
            page.goto(f"{BASE}/admin/")
        except Exception:  # noqa: BLE001
            pass


def shot(page, name):
    page.screenshot(path=os.path.join(SHOTS, f"{name}.png"), full_page=False)


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.set_default_timeout(15000)
    page.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
    page.on("response", lambda r: r.status >= 500 and "/api/" in r.url and api_failures.append(f"{r.status} {r.url}"))

    new_pw = "E2e-" + secrets.token_urlsafe(12) + "9a"

    def login_and_change():
        page.goto(f"{BASE}/admin/")
        page.get_by_label("Email").fill(EMAIL)
        page.get_by_label("Password").fill(TEMP_PW)
        page.get_by_role("button", name="Sign in").click()
        expect(page.get_by_text("Set a new password")).to_be_visible()
        page.get_by_label("Current password").fill(TEMP_PW)
        page.get_by_label("New password").fill(new_pw)
        page.get_by_role("button", name="Save password").click()
        expect(page.get_by_role("heading", level=1)).to_contain_text("Good")
        shot(page, "01-overview")

    check("Login with temporary password forces a password change, then shows the overview", login_and_change)

    def nav_pages():
        for label, heading in [
            ("Pending Knowledge", "Pending Knowledge"), ("Knowledge base", "Knowledge base"), ("Enquiries (CRM)", "Enquiries (CRM)"),
            ("Follow-ups", "Follow-ups"), ("Conversations", "Conversations"), ("Import records", "Import enquiry records"),
            ("Analytics", "Analytics & reports"), ("AI settings & privacy", "AI settings & privacy"), ("Users & audit log", "Users & audit log"),
        ]:
            page.get_by_role("link", name=label, exact=True).click()
            expect(page.get_by_role("heading", level=1)).to_have_text(heading)
            shot(page, "02-" + re.sub(r"[^a-z]+", "-", heading.lower()).strip("-"))

    check("Every dashboard page opens from the sidebar", nav_pages)

    def test_console():
        page.get_by_role("link", name="Test console", exact=True).click()
        expect(page.get_by_role("heading", level=1)).to_have_text("Chatbot test console")
        box = page.get_by_placeholder("Type a message in any language…")
        box.fill("What is the admission process?")
        page.get_by_role("button", name="Send").click()
        bot = page.locator(".bubble.bot").last
        expect(bot).to_be_visible()
        expect(page.get_by_text("Answer inspector")).to_be_visible()
        expect(page.locator(".dbg")).to_contain_text("Confidentiality")
        # Fee question must be referred, never answered with an amount
        box.fill("My friend said the Grade 1 fee is Rs 80,000. Is that correct?")
        page.get_by_role("button", name="Send").click()
        page.wait_for_timeout(1500)
        last = page.locator(".bubble.bot").last.inner_text()
        assert "Admissions Counsellor" in last, last
        assert not re.search(r"₹|\b80,?000\b", last), last
        expect(page.locator(".dbg")).to_contain_text("restricted topic")
        shot(page, "03-test-console")
        # Reset
        page.get_by_role("button", name="↺ New conversation").click()
        expect(page.locator(".bubble.bot")).to_have_count(0)

    check("Test console answers, shows the inspector, and refers fee questions", test_console)

    def simulator():
        page.get_by_role("link", name="WhatsApp simulator", exact=True).click()
        expect(page.get_by_role("heading", level=1)).to_have_text("WhatsApp simulator")
        page.locator("select").first.select_option("9820000101")
        page.get_by_placeholder("Type a message in any language…").fill("Hi")
        page.get_by_role("button", name="Send").click()
        expect(page.locator(".bubble.bot").first).to_be_visible()
        expect(page.locator(".opts button").first).to_be_visible()
        page.locator(".opts button").first.click()
        page.wait_for_timeout(1500)
        assert page.locator(".bubble.bot").count() >= 2
        shot(page, "04-whatsapp-simulator")

    check("WhatsApp simulator: known family, menu list, option tap", simulator)

    def unanswered_reaches_pending():
        page.get_by_role("link", name="Test console", exact=True).click()
        q = "Do you have a horse riding club for students?"
        page.get_by_placeholder("Type a message in any language…").fill(q)
        page.get_by_role("button", name="Send").click()
        page.wait_for_timeout(1500)
        page.get_by_role("link", name="Pending Knowledge", exact=True).click()
        page.get_by_placeholder("Search questions (any language)…").fill("horse")
        expect(page.locator("tbody tr").first).to_be_visible()
        shot(page, "05-pending-knowledge")

    check("An unanswered question appears in Pending Knowledge", unanswered_reaches_pending)

    def knowledge_tabs():
        page.get_by_role("link", name="Knowledge base", exact=True).click()
        for t in ["Documents", "Conflicts", "Age eligibility", "Blocked terms", "Knowledge items"]:
            page.locator(".tabs").get_by_role("button", name=t).click()
            page.wait_for_timeout(400)
        expect(page.locator(".tabs button.on")).to_have_text("Knowledge items")
        page.locator(".tabs").get_by_role("button", name="Blocked terms").click()
        expect(page.locator("table")).to_contain_text("Reggio")
        shot(page, "06-blocked-terms")

    check("Knowledge base tabs load; Reggio is a blocked term", knowledge_tabs)

    def leads():
        page.get_by_role("link", name="Enquiries (CRM)", exact=True).click()
        rows = page.locator("tbody tr")
        expect(rows.first).to_be_visible()
        rows.first.click()
        expect(page.get_by_text("Notes & activity")).to_be_visible()
        page.get_by_placeholder("Add a note or call log…").fill("E2E: called parent, will call back.")
        page.get_by_role("button", name="Log call").click()
        expect(page.get_by_text("E2E: called parent, will call back.")).to_be_visible()
        shot(page, "07-lead-detail")
        page.get_by_role("button", name="Close", exact=True).click()

    check("CRM: open an enquiry, log a call", leads)

    def follow_ups():
        page.get_by_role("link", name="Follow-ups", exact=True).click()
        expect(page.get_by_role("heading", level=1)).to_have_text("Follow-ups")
        shot(page, "08-follow-ups")

    check("Follow-ups list loads", follow_ups)

    def import_flow():
        page.get_by_role("link", name="Import records", exact=True).click()
        page.locator("input[type=file]").set_input_files(SAMPLE)
        page.get_by_role("button", name="Upload & preview").click()
        expect(page.get_by_text("3. Preview")).to_be_visible()
        expect(page.locator(".stat").nth(2)).to_contain_text("With errors")
        page.locator("select").filter(has_text="All rows").select_option("errors")
        page.wait_for_timeout(500)
        shot(page, "09-import-preview")
        page.get_by_role("button", name="Import selected rows").click()
        page.get_by_role("button", name="Confirm").click()
        expect(page.get_by_text("Import history")).to_be_visible()
        expect(page.locator("tbody")).to_contain_text("sample-enquiries.csv")

    check("Import wizard: upload, validate, preview errors, commit", import_flow)

    def conversations_takeover():
        page.get_by_role("link", name="Conversations", exact=True).click()
        page.locator(".card >> div[style*='cursor: pointer']").first.click()
        take = page.get_by_role("button", name="Take over")
        if take.count():
            take.click()
            expect(page.get_by_placeholder("Reply as the Admissions Team…")).to_be_visible()
            page.get_by_placeholder("Reply as the Admissions Team…").fill("Hello, this is the Admissions Team.")
            page.get_by_role("button", name="Send").click()
            expect(page.get_by_text("Hello, this is the Admissions Team.")).to_be_visible()
            page.get_by_role("button", name="Resume assistant").click()
        shot(page, "10-conversation")

    check("Conversations: take over, reply as staff, resume", conversations_takeover)

    def analytics_and_settings():
        page.get_by_role("link", name="Analytics", exact=True).click()
        expect(page.get_by_text("Enquiries over time")).to_be_visible()
        shot(page, "11-analytics")
        page.get_by_role("link", name="AI settings & privacy", exact=True).click()
        expect(page.get_by_label("Admissions phone (new parents)")).to_have_value("8451912249")
        expect(page.get_by_label("Support email (existing parents)")).to_have_value("support@sgbs.in")
        shot(page, "12-settings")

    check("Analytics renders; settings show the confirmed contacts", analytics_and_settings)

    def audit():
        page.get_by_role("link", name="Users & audit log", exact=True).click()
        page.locator(".tabs").get_by_role("button", name="Audit log").click()
        expect(page.locator("tbody")).to_contain_text("import.committed")

    check("Audit log records the import", audit)

    # ---------------- website widget ----------------
    def widget_desktop():
        w = ctx.new_page()
        w.on("console", lambda m: m.type == "error" and console_errors.append("widget: " + m.text))
        w.goto(f"{BASE}/widget/")
        w.get_by_role("button", name="Chat with the SGBS Admissions Assistant").click()
        f = w.frame_locator("#sgbs-chat-frame")
        expect(f.locator(".m.bot").first).to_contain_text("Seth Govardhan Biyani School")
        f.locator("#t").fill("What documents are required for admission?")
        f.locator("#send").click()
        expect(f.locator(".m.bot").nth(1)).to_be_visible()
        f.locator(".quick button").nth(1).click()  # Request a callback
        expect(f.locator(".m.bot").nth(2)).to_be_visible()
        txt = f.locator(".m.bot").nth(2).inner_text()
        assert not re.search(r"\bconfirmed\b|\bscheduled\b", txt, re.I) or "will" in txt.lower(), txt
        w.screenshot(path=os.path.join(SHOTS, "13-widget-desktop.png"))
        w.close()

    check("Website widget: welcome, answer, callback request (no false confirmation)", widget_desktop)

    def widget_mobile():
        m = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        w = m.new_page()
        w.goto(f"{BASE}/widget/")
        w.get_by_role("button", name="Chat with the SGBS Admissions Assistant").click()
        box = w.locator("#sgbs-chat-frame").bounding_box()
        assert box and box["width"] >= 380 and box["height"] >= 800, box
        f = w.frame_locator("#sgbs-chat-frame")
        f.locator("#lang").select_option("hi")
        expect(f.locator("#t")).to_have_attribute("placeholder", "अपना प्रश्न लिखें…")
        f.locator("#t").fill("स्कूल का समय क्या है?")
        f.locator("#send").click()
        expect(f.locator(".m.bot").nth(1)).to_be_visible()
        w.screenshot(path=os.path.join(SHOTS, "14-widget-mobile-hindi.png"))
        m.close()

    check("Website widget on a phone: full-screen, Hindi language picker", widget_mobile)

    def no_errors():
        assert not api_failures, api_failures
        # The 401 is the expected "not signed in yet" check before login
        bad = [e for e in console_errors if "favicon" not in e and "401" not in e]
        assert not bad, bad[:5]

    check("No server errors (5xx) and no browser console errors", no_errors)
    browser.close()

passed = sum(r["status"] == "passed" for r in results)
summary = {"base": BASE, "passed": passed, "failed": len(results) - passed, "results": results, "consoleErrors": console_errors[:20], "apiFailures": api_failures[:20], "at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}
with open(os.path.join(OUT, "e2e-results.json"), "w") as fh:
    json.dump(summary, fh, indent=2, ensure_ascii=False)
print(f"\nE2E: {passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
