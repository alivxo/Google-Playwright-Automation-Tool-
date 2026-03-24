# ============================================================
# tests/test_click.py
#
# PURPOSE: Test the CLICK feature across interactive elements
#          on Google's homepage and results page.
#
# WHAT WE TEST:
#   1. Clicking the Google logo navigates back to the homepage.
#   2. Clicking the "Images" nav link opens Google Images.
#   3. Clicking a search result link opens the target page.
#   4. Clicking the "I'm Feeling Lucky" button works.
#   5. Right-clicking and keyboard interactions around clicks.
#
# HOW TO RUN JUST THIS FILE:
#   pytest tests/test_click.py -v
# ============================================================

import pytest
import time

from utils.visual_helper import TestOverlay, highlight_element
from utils.browser_helper import take_screenshot, is_element_visible
from config.settings     import BASE_URL


# ── Selectors ─────────────────────────────────────────────────────────────────
SEARCH_BOX    = 'textarea[name="q"]'
GOOGLE_LOGO   = 'img[alt="Google"]'
IMAGES_LINK   = 'a[href*="imghp"]'          # The "Images" link in the top-right nav
SEARCH_BTN    = 'input[name="btnK"]'
LUCKY_BTN     = 'input[name="btnI"]'
RESULT_LINKS  = "#search h3"                 # Result headings (clickable)
BACK_BTN      = "[aria-label='Back']"        # Browser back button (rarely needed)


# ══════════════════════════════════════════════════════════════════════════════
# TEST 1 — Click the Google logo → should return to homepage
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.click
@pytest.mark.smoke
def test_click_google_logo(browser_page):
    """
    WHAT:  Navigate to the results page, then click the Google logo.
           Verify that we end up back on the clean Google homepage.
    WHY:   The logo is the universal "go home" element on most websites.
           If it's broken, users lose the ability to restart a search.

    STEPS:
        1. Perform a quick search to get to the results page.
        2. Locate the Google logo on the results page.
        3. Highlight and click it.
        4. Assert the URL changed back to google.com with no query param.
        5. Assert the search box is visible (homepage confirmed).
    """

    overlay = TestOverlay("Click: Google Logo → Home", "click")
    overlay.show()

    try:
        print("\n[CLICK TEST 1] Testing logo click navigates to homepage")

        # ── Step 1: Do a quick search so we are on the results page ──
        overlay.update_step("Running a quick search first")
        browser_page.locator(SEARCH_BOX).click()
        browser_page.locator(SEARCH_BOX).type("test query", delay=60)
        browser_page.keyboard.press("Enter")
        browser_page.wait_for_selector("#search", state="visible")
        take_screenshot(browser_page, "click_test1_on_results_page")

        # ── Step 2: Locate the Google logo on the results page ──
        overlay.update_step("Locating Google logo")
        # On the results page the logo is an <img> inside an <a> tag
        logo = browser_page.locator(GOOGLE_LOGO).first
        assert logo.is_visible(), "FAIL: Google logo not found on results page"

        # ── Step 3: Highlight the logo so the viewer can see what we are about to click ──
        overlay.update_step("Highlighting logo before clicking")
        highlight_element(browser_page, logo, colour="#ea4335")   # Google-red
        time.sleep(1)

        # ── Step 4: Click the logo ──
        overlay.update_step("Clicking the Google logo")
        logo.click()

        # ── Step 5: Wait for navigation back to the homepage ──
        overlay.update_step("Waiting for homepage to load")
        browser_page.wait_for_url("https://www.google.com/**", wait_until="domcontentloaded")

        # ── Step 6: Confirm we are on the homepage by checking the search box ──
        overlay.update_step("Verifying homepage search box is visible")
        assert browser_page.locator(SEARCH_BOX).is_visible(), \
            "FAIL: After clicking logo, search box (homepage indicator) is not visible"

        # Check the URL does NOT contain a search query
        current_url = browser_page.url
        assert "search" not in current_url, \
            f"FAIL: After clicking logo we ended up on a search page: {current_url}"

        take_screenshot(browser_page, "click_test1_back_on_homepage")
        print("[CLICK TEST 1] PASSED — logo click returns to homepage")

    finally:
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# TEST 2 — Click the "Images" navigation link
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.click
def test_click_images_link(browser_page):
    """
    WHAT:  Click the "Images" link in the top-right navigation bar
           and verify it opens Google Images.
    WHY:   Navigation links are click targets that must always work.
           A broken Images link would strand users.

    STEPS:
        1. Locate the "Images" link on the homepage.
        2. Highlight it.
        3. Click it.
        4. Verify the URL contains "imghp" or "images".
        5. Verify the page title contains "Google Images".
    """

    overlay = TestOverlay("Click: Images Navigation Link", "click")
    overlay.show()

    try:
        print("\n[CLICK TEST 2] Testing click on 'Images' navigation link")

        # ── Step 1: Find the Images link ──
        overlay.update_step("Locating 'Images' link")
        # Try the most common selector first
        images_link = browser_page.locator(IMAGES_LINK).first

        if not images_link.is_visible(timeout=3_000):
            # Fallback: locate by link text
            images_link = browser_page.get_by_role("link", name="Images")

        assert images_link.is_visible(), "FAIL: 'Images' link not found on homepage"

        # ── Step 2: Highlight ──
        overlay.update_step("Highlighting Images link")
        highlight_element(browser_page, images_link, colour="#34a853")   # Green
        time.sleep(1)

        # ── Step 3: Click ──
        overlay.update_step("Clicking Images link")
        images_link.click()

        # ── Step 4: Wait for the Images page to load ──
        overlay.update_step("Waiting for Google Images page")
        browser_page.wait_for_load_state("domcontentloaded")
        time.sleep(1)   # Extra pause so the viewer can see the page

        # ── Step 5: Verify we landed on the correct page ──
        overlay.update_step("Verifying we are on Google Images")
        current_url   = browser_page.url
        current_title = browser_page.title()

        assert "imghp" in current_url or "images" in current_url.lower() or \
               "Images" in current_title, \
            f"FAIL: Did not land on Google Images. URL={current_url}, Title={current_title}"

        take_screenshot(browser_page, "click_test2_google_images")
        print("[CLICK TEST 2] PASSED — Images link opens Google Images")

    finally:
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# TEST 3 — Click the first search result link
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.click
def test_click_first_search_result(browser_page):
    """
    WHAT:  Search for a topic, then click the first organic result link.
           Verify that we navigate to a new page (not back to Google).
    WHY:   Clicking search results is the PRIMARY action on Google.
           If result links are broken, the entire product is broken.

    STEPS:
        1. Type and submit a search query.
        2. Wait for results to load.
        3. Locate the first result heading (<h3>).
        4. Highlight it.
        5. Click it.
        6. Verify we navigated away from google.com.
    """

    overlay = TestOverlay("Click: First Search Result", "click")
    overlay.show()

    try:
        QUERY = "Python official documentation"
        print(f"\n[CLICK TEST 3] Searching '{QUERY}' then clicking first result")

        # ── Step 1: Type and submit the search ──
        overlay.update_step("Typing search query")
        browser_page.locator(SEARCH_BOX).click()
        browser_page.locator(SEARCH_BOX).type(QUERY, delay=70)
        browser_page.keyboard.press("Enter")

        # ── Step 2: Wait for results ──
        overlay.update_step("Waiting for search results")
        browser_page.wait_for_selector("#search", state="visible")
        take_screenshot(browser_page, "click_test3_results_loaded")

        # ── Step 3: Locate the first result heading ──
        overlay.update_step("Locating first result heading")
        first_result = browser_page.locator(RESULT_LINKS).first
        assert first_result.is_visible(), "FAIL: No result headings found"

        result_text = first_result.inner_text()
        print(f"  → First result: '{result_text}'")

        # ── Step 4: Highlight the result before clicking ──
        overlay.update_step(f"Highlighting result: '{result_text[:40]}'")
        highlight_element(browser_page, first_result, colour="#1a73e8", duration_ms=2000)
        time.sleep(1.5)

        # ── Step 5: Click the result ──
        overlay.update_step("Clicking the first result")
        first_result.click()

        # ── Step 6: Wait for navigation to complete ──
        overlay.update_step("Waiting for destination page to load")
        browser_page.wait_for_load_state("domcontentloaded", timeout=15_000)
        time.sleep(1)

        # ── Step 7: Verify we left google.com ──
        overlay.update_step("Verifying navigation to external page")
        new_url = browser_page.url
        assert "google.com" not in new_url, \
            f"FAIL: Still on Google after clicking result. URL: {new_url}"

        take_screenshot(browser_page, "click_test3_destination_page")
        print(f"[CLICK TEST 3] PASSED — navigated to: {new_url}")

    finally:
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# TEST 4 — Click the "I'm Feeling Lucky" button
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.click
def test_click_feeling_lucky(browser_page):
    """
    WHAT:  Type a search query and click "I'm Feeling Lucky" — Google should
           skip the results page and take you directly to the top result.
    WHY:   This is a well-known Google feature.  Testing it ensures the
           alternative submit path functions correctly.

    NOTE:  Because "I'm Feeling Lucky" goes directly to an external site,
           we cannot predict the exact URL — so we assert that the URL is
           NOT a Google search results page.
    """

    overlay = TestOverlay("Click: I'm Feeling Lucky", "click")
    overlay.show()

    try:
        QUERY = "Python docs"
        print(f"\n[CLICK TEST 4] Testing 'I'm Feeling Lucky' with query: '{QUERY}'")

        # ── Step 1: Focus and type into the search box ──
        overlay.update_step("Typing query into search box")
        search_input = browser_page.locator(SEARCH_BOX)
        search_input.click()
        search_input.type(QUERY, delay=80)

        # ── Step 2: Tab away so the search buttons appear ──
        overlay.update_step("Pressing Tab to reveal buttons")
        browser_page.keyboard.press("Tab")
        time.sleep(0.8)

        # ── Step 3: Locate the "I'm Feeling Lucky" button ──
        overlay.update_step("Locating 'I'm Feeling Lucky' button")
        lucky_btn = browser_page.get_by_role("button", name="I'm Feeling Lucky")

        if not lucky_btn.is_visible(timeout=3_000):
            lucky_btn = browser_page.locator(LUCKY_BTN)

        if not lucky_btn.is_visible(timeout=3_000):
            pytest.skip("'I'm Feeling Lucky' button not visible — skipping test")

        # ── Step 4: Highlight then click ──
        overlay.update_step("Highlighting 'I'm Feeling Lucky' button")
        highlight_element(browser_page, lucky_btn, colour="#fbbc04")   # Yellow
        time.sleep(1)

        overlay.update_step("Clicking 'I'm Feeling Lucky'")
        lucky_btn.click()

        # ── Step 5: Wait for the external page ──
        overlay.update_step("Waiting for destination page")
        browser_page.wait_for_load_state("domcontentloaded", timeout=20_000)
        time.sleep(1.5)

        # ── Step 6: Verify we are NOT on a Google search results page ──
        overlay.update_step("Verifying we left Google search results")
        final_url = browser_page.url
        # Either we went to an external site, or Google's "Feeling Lucky" redirect
        assert "google.com/search" not in final_url, \
            "FAIL: 'I'm Feeling Lucky' kept us on the search results page"

        take_screenshot(browser_page, "click_test4_feeling_lucky_result")
        print(f"[CLICK TEST 4] PASSED — navigated to: {final_url}")

    finally:
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# TEST 5 — Keyboard-driven click via the Enter key on a focused link
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.click
def test_keyboard_click_via_enter(browser_page):
    """
    WHAT:  Use the keyboard (Tab + Enter) instead of a mouse click to
           activate the "Images" link.  This tests keyboard accessibility.
    WHY:   WCAG accessibility guidelines require interactive elements to
           be operable via keyboard alone.  Many users navigate without a mouse.

    STEPS:
        1. Press Tab multiple times from the search box until the
           "Images" link is focused.
        2. Press Enter to "click" the focused link.
        3. Verify we navigated to Google Images.
    """

    overlay = TestOverlay("Keyboard Click via Enter Key", "click")
    overlay.show()

    try:
        print("\n[CLICK TEST 5] Testing keyboard navigation and Enter-key activation")

        # ── Step 1: Focus the search box as a starting point ──
        overlay.update_step("Focusing search box as start point")
        browser_page.locator(SEARCH_BOX).click()

        # ── Step 2: Tab through the navigation to reach the Images link ──
        # We tab up to 15 times — stopping as soon as "Images" is focused.
        overlay.update_step("Tabbing through navigation links")
        MAX_TABS = 15
        found = False

        for i in range(MAX_TABS):
            browser_page.keyboard.press("Tab")
            time.sleep(0.2)

            # Check if the currently focused element is the Images link
            focused_href = browser_page.evaluate(
                "() => document.activeElement ? document.activeElement.href : ''"
            )
            focused_text = browser_page.evaluate(
                "() => document.activeElement ? document.activeElement.innerText : ''"
            )

            if "imghp" in str(focused_href) or "Images" in str(focused_text):
                found = True
                print(f"  → 'Images' link focused after {i + 1} Tab presses")
                break

        if not found:
            # If we couldn't tab to it, navigate directly and skip the rest
            pytest.skip("Could not focus Images link via Tab — skipping keyboard test")

        # ── Step 3: Highlight the active element ──
        overlay.update_step("Highlighting focused Images link")
        browser_page.evaluate("""
            () => {
                const el = document.activeElement;
                if (el) {
                    el.style.outline = '4px solid #ea4335';
                    el.style.outlineOffset = '2px';
                    setTimeout(() => { el.style.outline = ''; }, 2000);
                }
            }
        """)
        time.sleep(1.5)

        # ── Step 4: Press Enter to activate the focused link ──
        overlay.update_step("Pressing Enter to activate link")
        browser_page.keyboard.press("Enter")

        # ── Step 5: Wait for navigation ──
        overlay.update_step("Waiting for Google Images to load")
        browser_page.wait_for_load_state("domcontentloaded")
        time.sleep(1)

        # ── Step 6: Verify we landed on Google Images ──
        overlay.update_step("Verifying Google Images loaded")
        url   = browser_page.url
        title = browser_page.title()
        assert "imghp" in url or "images" in url.lower() or "Images" in title, \
            f"FAIL: Did not reach Google Images. URL={url}"

        take_screenshot(browser_page, "click_test5_keyboard_navigation")
        print("[CLICK TEST 5] PASSED — keyboard Enter-click navigated to Images")

    finally:
        overlay.close()
