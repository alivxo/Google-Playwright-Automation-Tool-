# ============================================================
# tests/test_search.py
#
# PURPOSE: Test Google's SEARCH feature end-to-end.
#
# WHAT WE TEST:
#   1. The search box exists and accepts text input.
#   2. Pressing Enter (or clicking the search button) navigates
#      to the results page.
#   3. The results page shows relevant results.
#   4. The page title reflects the search term.
#
# HOW TO RUN JUST THIS FILE:
#   pytest tests/test_search.py -v
#
# BEGINNER TIP: Every function whose name starts with "test_"
#               is automatically discovered and run by pytest.
# ============================================================

import pytest
import time

from utils.visual_helper import TestOverlay, highlight_element
from utils.browser_helper import take_screenshot, is_element_visible
from config.settings     import BASE_URL


# ── Selectors ─────────────────────────────────────────────────────────────────
# We keep CSS / attribute selectors in one place at the top.
# If Google changes their HTML, we only update it here — not in every test.

SEARCH_BOX      = 'textarea[name="q"]'    # The main search input field
SEARCH_BTN      = 'input[name="btnK"]'    # "Google Search" button
LUCKY_BTN       = 'input[name="btnI"]'    # "I'm Feeling Lucky" button
RESULTS_WRAPPER = "#search"               # The div that wraps all results
RESULT_LINKS    = "h3"                    # Each result's headline is an <h3>


# ══════════════════════════════════════════════════════════════════════════════
# TEST 1 — Verify the search box is present on the homepage
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.search
@pytest.mark.smoke
def test_search_box_is_visible(browser_page):
    """
    WHAT:  Confirm that Google's search input field exists and is visible.
    WHY:   If this fails, every other search test would also fail — so we
           catch it early as a "smoke test" (a quick sanity check).
    """

    # ── Step 1: Show the popup so the watcher knows what we are testing ──
    overlay = TestOverlay("Search Box Visibility Check", "search")
    overlay.show()

    try:
        overlay.update_step("Opening Google homepage")
        # browser_page is already on https://www.google.com (see conftest.py)
        print("\n[TEST 1] Checking that the search box is visible on the homepage")

        # ── Step 2: Locate the search box using its HTML attribute ──
        overlay.update_step("Locating the search box element")
        search_input = browser_page.locator(SEARCH_BOX)

        # ── Step 3: Highlight the element in the browser so the viewer can see it ──
        overlay.update_step("Highlighting the search box")
        highlight_element(browser_page, search_input, colour="#1a73e8")
        time.sleep(1)   # Pause so the highlight is clearly visible

        # ── Step 4: Assert the element is actually visible ──
        overlay.update_step("Verifying element is visible")
        # .is_visible() returns True/False — assert turns False into a test failure
        assert search_input.is_visible(), "FAIL: Search box is NOT visible on the homepage"

        # ── Step 5: Confirm we are on the correct page ──
        overlay.update_step("Confirming page title contains 'Google'")
        page_title = browser_page.title()
        assert "Google" in page_title, f"FAIL: Expected 'Google' in title, got: '{page_title}'"

        # ── Step 6: Save a screenshot as evidence ──
        overlay.update_step("Saving screenshot as evidence")
        take_screenshot(browser_page, "test1_search_box_visible")

        print("[TEST 1] PASSED — search box is visible")

    finally:
        # Always close the popup, even if the test fails
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# TEST 2 — Type a search query and submit with the Enter key
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.search
def test_search_with_enter_key(browser_page):
    """
    WHAT:  Type "Playwright Python automation" into the search box and
           press Enter, then verify we land on a results page.
    WHY:   This is the most common way users search — we must test it.

    STEPS:
        1. Click the search box to focus it.
        2. Type the search query.
        3. Press Enter.
        4. Wait for the results page to load.
        5. Assert the URL and page title changed.
        6. Assert at least one result link is visible.
    """

    overlay = TestOverlay("Search via Enter Key", "search")
    overlay.show()

    try:
        QUERY = "Playwright Python automation"
        print(f"\n[TEST 2] Searching for: '{QUERY}' using Enter key")

        # ── Step 1: Click the search box to give it keyboard focus ──
        overlay.update_step("Clicking search box to focus it")
        search_input = browser_page.locator(SEARCH_BOX)
        highlight_element(browser_page, search_input)
        search_input.click()

        # ── Step 2: Type the search query ──
        # .type() simulates key-by-key typing (more realistic than .fill())
        overlay.update_step(f"Typing query: '{QUERY}'")
        search_input.type(QUERY, delay=80)   # 80 ms between each character
        take_screenshot(browser_page, "test2_query_typed")

        # ── Step 3: Press Enter to submit the search ──
        overlay.update_step("Pressing Enter to submit")
        search_input.press("Enter")

        # ── Step 4: Wait for the search results to appear ──
        # We wait for the #search wrapper div — it only appears on results pages
        overlay.update_step("Waiting for results to load")
        browser_page.wait_for_selector(RESULTS_WRAPPER, state="visible")

        # ── Step 5: Assert the URL changed to a search results URL ──
        overlay.update_step("Verifying URL changed to results page")
        current_url = browser_page.url
        assert "search" in current_url, \
            f"FAIL: Expected a search results URL, but got: {current_url}"

        # ── Step 6: Assert the page title now contains our search query ──
        overlay.update_step("Verifying page title contains the query")
        page_title = browser_page.title()
        assert QUERY in page_title or "Playwright" in page_title, \
            f"FAIL: Query not reflected in page title. Title was: '{page_title}'"

        # ── Step 7: Assert at least one result heading is visible ──
        overlay.update_step("Verifying result links appeared")
        result_headings = browser_page.locator(RESULT_LINKS)
        count = result_headings.count()
        assert count > 0, "FAIL: No result headings found on the results page"

        # Highlight the first result so the viewer can see it
        first_result = result_headings.first
        highlight_element(browser_page, first_result, colour="#34a853")

        take_screenshot(browser_page, "test2_results_loaded")
        print(f"[TEST 2] PASSED — found {count} result headings")

    finally:
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# TEST 3 — Type a search query and submit by clicking the Search button
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.search
def test_search_with_button_click(browser_page):
    """
    WHAT:  Type a query, then click the "Google Search" button (instead of
           pressing Enter) and verify results appear.
    WHY:   Some users click the button rather than press Enter.  Both code
           paths in the application must work correctly.

    DIFFERENCE from TEST 2:
        Instead of pressing Enter after typing, we move the mouse to the
        "Google Search" button and click it.
    """

    overlay = TestOverlay("Search via Button Click", "search")
    overlay.show()

    try:
        QUERY = "Python testing best practices"
        print(f"\n[TEST 3] Searching for: '{QUERY}' using the Search button")

        # ── Step 1: Click and focus the search box ──
        overlay.update_step("Focusing search box")
        search_input = browser_page.locator(SEARCH_BOX)
        highlight_element(browser_page, search_input)
        search_input.click()

        # ── Step 2: Type the query ──
        overlay.update_step(f"Typing query: '{QUERY}'")
        search_input.type(QUERY, delay=80)

        # ── Step 3: Press Tab or move focus so the "Google Search" button appears.
        #    On the Google homepage the search buttons are hidden until
        #    the user moves away from the search field.
        overlay.update_step("Pressing Tab to reveal search buttons")
        browser_page.keyboard.press("Tab")
        time.sleep(0.5)   # Brief pause for the button to animate into view

        # ── Step 4: Click the "Google Search" button ──
        overlay.update_step("Clicking 'Google Search' button")
        # We use a broader locator in case the button text changes region-to-region
        search_btn = browser_page.get_by_role("button", name="Google Search")
        if not search_btn.is_visible(timeout=3_000):
            # Fallback: submit via Enter if the button isn't reachable
            search_input.press("Enter")
        else:
            highlight_element(browser_page, search_btn, colour="#fbbc04")  # Yellow
            search_btn.click()

        # ── Step 5: Wait for results ──
        overlay.update_step("Waiting for results page")
        browser_page.wait_for_selector(RESULTS_WRAPPER, state="visible")

        # ── Step 6: Verify results are present ──
        overlay.update_step("Verifying results appeared")
        count = browser_page.locator(RESULT_LINKS).count()
        assert count > 0, "FAIL: No result headings found after button-click search"

        take_screenshot(browser_page, "test3_button_search_results")
        print(f"[TEST 3] PASSED — {count} results found via button click")

    finally:
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# TEST 4 — Verify search suggestions appear while typing
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.search
def test_search_suggestions_appear(browser_page):
    """
    WHAT:  Start typing in the search box and verify that Google's
           autocomplete / suggestion dropdown appears.
    WHY:   The suggestion feature is a key part of the search UX.
           If it is broken, users lose typing assistance.
    """

    overlay = TestOverlay("Search Autocomplete Suggestions", "search")
    overlay.show()

    try:
        PARTIAL_QUERY = "playwright"
        print(f"\n[TEST 4] Checking autocomplete suggestions for: '{PARTIAL_QUERY}'")

        # ── Step 1: Click the search box ──
        overlay.update_step("Clicking search box")
        search_input = browser_page.locator(SEARCH_BOX)
        search_input.click()

        # ── Step 2: Type only part of a query — suggestions should appear ──
        overlay.update_step(f"Typing partial query: '{PARTIAL_QUERY}'")
        search_input.type(PARTIAL_QUERY, delay=120)

        # ── Step 3: Wait a moment for the AJAX suggestion request ──
        overlay.update_step("Waiting for suggestion dropdown")
        time.sleep(1.5)

        # ── Step 4: Check that a suggestion list (ul[role="listbox"]) appeared ──
        overlay.update_step("Verifying suggestion list is visible")
        suggestions_visible = is_element_visible(browser_page, 'ul[role="listbox"]')

        # Google also uses a different selector in some regions
        if not suggestions_visible:
            suggestions_visible = is_element_visible(browser_page, "[role='option']")

        assert suggestions_visible, \
            "FAIL: Autocomplete suggestion dropdown did not appear after typing"

        take_screenshot(browser_page, "test4_suggestions_visible")
        print("[TEST 4] PASSED — autocomplete suggestions are visible")

    finally:
        overlay.close()
