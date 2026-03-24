# ============================================================
# tests/step_defs/test_navigation_bdd.py
#
# PURPOSE: Step definitions for tests/features/navigation.feature.
#          Tests tab navigation on Google search results pages
#          (Images, News, Videos, All).
#
# HOW TO RUN:
#   pytest tests/step_defs/test_navigation_bdd.py -v
#
# HOW TO RUN ONLY THIS FEATURE:
#   pytest tests/step_defs/test_navigation_bdd.py -v -m navigation
#
# BEGINNER TIP:
#   Every "Given / When / Then / And" line in navigation.feature
#   must have a matching Python function here.  pytest-bdd connects
#   them automatically by matching the decorated text to the
#   Gherkin sentence.
# ============================================================

import time
import pytest
from pytest_bdd import scenarios, given, when, then, parsers

from utils.browser_helper import take_screenshot, is_element_visible
from utils.visual_helper  import TestOverlay, highlight_element
from config.settings      import BASE_URL

# ── Link this file to the feature file ────────────────────────────────────────
# `scenarios()` tells pytest-bdd to register every scenario in the .feature
# file as an individual pytest test function.
scenarios("../features/navigation.feature")


# ── Selectors ─────────────────────────────────────────────────────────────────
SEARCH_BOX = 'textarea[name="q"]'

# Google's results tabs sit inside a <div role="navigation"> bar.
# Each tab is a link whose text matches the tab label.
RESULTS_NAV = 'div[role="navigation"]'

# Markers that confirm which tab is currently active / loaded
IMAGE_RESULT_SELECTOR  = 'div[data-attrid="images universal"],' \
                         ' g-img, img[data-iml], [jsname="N9Xkfe"]'
NEWS_RESULT_SELECTOR   = 'div[data-hveid] g-card,' \
                         ' [data-news-doc-id], .WlydOe, div.SoaBEf'
VIDEO_RESULT_SELECTOR  = 'div[data-init-vis="true"] g-inner-card,' \
                         ' ytd-video-renderer, div.RzdJxc, .g-blk'
WEB_RESULT_SELECTOR    = '#search h3'    # Organic results are always <h3> headings


# ══════════════════════════════════════════════════════════════════════════════
# BACKGROUND steps  — run before EVERY scenario in this feature
# ══════════════════════════════════════════════════════════════════════════════

@given("I am on the Google homepage")
def on_google_homepage(browser_page):
    """
    The browser_page fixture (conftest.py) already navigates to BASE_URL
    before handing control to us.  We just confirm it loaded correctly.

    NOTE: pytest-bdd shares fixtures across all step-def files, so this
    step is defined in test_search_bdd.py too — pytest-bdd will use
    whichever definition it finds first without raising a conflict,
    as long as both definitions do the same thing.
    """
    assert browser_page.url.startswith("https://www.google.com"), \
        f"Expected Google homepage, but current URL is: {browser_page.url}"


@given(parsers.parse('I have searched for "{query}"'))
def have_searched_for(browser_page, query):
    """
    Type the given query and press Enter so every scenario starts
    on a results page rather than the homepage.

    This is the Background step — it runs automatically before each
    scenario so we don't have to repeat the search step everywhere.

    Parameters
    ----------
    query : str   The search term injected from the Gherkin Background line.
    """
    overlay = TestOverlay(f"Background: searching '{query}'", "default")
    overlay.show()

    try:
        overlay.update_step("Locating search box")
        search_input = browser_page.locator(SEARCH_BOX)
        highlight_element(browser_page, search_input)

        overlay.update_step(f"Typing: '{query}'")
        search_input.click()
        search_input.type(query, delay=70)   # Realistic typing speed

        overlay.update_step("Submitting search")
        browser_page.keyboard.press("Enter")

        overlay.update_step("Waiting for results to load")
        browser_page.wait_for_selector(WEB_RESULT_SELECTOR, state="visible")
        take_screenshot(browser_page, "nav_background_results_loaded")

    finally:
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# WHEN steps  — the action the user takes
# ══════════════════════════════════════════════════════════════════════════════

@when(parsers.parse('I click the "{tab_name}" results tab'))
def click_results_tab(browser_page, tab_name):
    """
    Locate a tab by its visible label text and click it.

    Google's tab bar uses <a> links inside a navigation region.
    We try three strategies in order:
      1. Exact role-based lookup  (most reliable)
      2. Text-content lookup       (fallback for dynamic DOM)
      3. Partial href lookup       (last resort)

    Parameters
    ----------
    tab_name : str   The tab label from the Gherkin step, e.g. "Images".
    """
    overlay = TestOverlay(f"Clicking '{tab_name}' tab", "default")
    overlay.show()

    try:
        overlay.update_step(f"Locating the '{tab_name}' tab")

        # ── Strategy 1: role=link with exact name ──
        tab = browser_page.get_by_role("link", name=tab_name, exact=True)

        # ── Strategy 2: link text (case-insensitive partial match) ──
        if not tab.is_visible(timeout=3_000):
            tab = browser_page.get_by_text(tab_name, exact=True).first

        assert tab.is_visible(timeout=5_000), \
            f"FAIL: '{tab_name}' tab not visible in the results navigation bar"

        # Highlight the tab before clicking so the viewer can see it
        overlay.update_step(f"Highlighting the '{tab_name}' tab")
        highlight_element(browser_page, tab, colour="#1a73e8", duration_ms=1500)
        time.sleep(0.8)

        # Click the tab and wait for the page content to update
        overlay.update_step(f"Clicking the '{tab_name}' tab")
        tab.click()
        browser_page.wait_for_load_state("domcontentloaded")
        time.sleep(1)   # Extra pause so the viewer can see the new results

        take_screenshot(browser_page, f"nav_tab_clicked_{tab_name.lower()}")

    finally:
        overlay.close()


# ══════════════════════════════════════════════════════════════════════════════
# THEN steps  — the expected outcome we assert
# ══════════════════════════════════════════════════════════════════════════════

@then("I should see image results on the page")
def should_see_image_results(browser_page):
    """
    Verify that the Images tab loaded by checking for image-specific
    elements in the DOM.

    Google uses several different selectors for image results depending
    on the region and layout version — we try a few and pass if any match.
    """
    overlay = TestOverlay("Verifying image results", "default")
    overlay.show()

    try:
        overlay.update_step("Checking for image result elements")

        # Check the URL first — it's the most reliable signal
        url = browser_page.url
        url_ok = "tbm=isch" in url or "udm=2" in url or "images" in url.lower()

        # Also try to find image tiles in the DOM
        dom_ok = (
            is_element_visible(browser_page, "g-img")
            or is_element_visible(browser_page, 'img[data-iml]')
            or is_element_visible(browser_page, '[jsname="N9Xkfe"]')
            or is_element_visible(browser_page, '#islrg')       # image results grid
        )

        assert url_ok or dom_ok, \
            f"FAIL: Image results not detected. URL={url}"

        take_screenshot(browser_page, "nav_image_results_confirmed")
        print("  ✓ Image results are visible")

    finally:
        overlay.close()


@then("I should see news results on the page")
def should_see_news_results(browser_page):
    """
    Verify that the News tab loaded by checking for news-specific
    elements (article cards) or the URL parameter.
    """
    overlay = TestOverlay("Verifying news results", "default")
    overlay.show()

    try:
        overlay.update_step("Checking for news result elements")

        url = browser_page.url
        url_ok = "tbm=nws" in url or "udm=14" in url

        dom_ok = (
            is_element_visible(browser_page, ".WlydOe")         # News card class
            or is_element_visible(browser_page, "div.SoaBEf")   # Article block
            or is_element_visible(browser_page, "[data-news-doc-id]")
            or is_element_visible(browser_page, "g-card")
        )

        assert url_ok or dom_ok, \
            f"FAIL: News results not detected. URL={url}"

        take_screenshot(browser_page, "nav_news_results_confirmed")
        print("  ✓ News results are visible")

    finally:
        overlay.close()


@then("I should see video results on the page")
def should_see_video_results(browser_page):
    """
    Verify that the Videos tab loaded by checking for video-specific
    elements or the URL parameter.
    """
    overlay = TestOverlay("Verifying video results", "default")
    overlay.show()

    try:
        overlay.update_step("Checking for video result elements")

        url = browser_page.url
        url_ok = "tbm=vid" in url or "udm=7" in url

        dom_ok = (
            is_element_visible(browser_page, ".RzdJxc")         # Video card
            or is_element_visible(browser_page, ".g-blk")
            or is_element_visible(browser_page, "g-inner-card")
            or is_element_visible(browser_page, '[data-init-vis="true"]')
        )

        assert url_ok or dom_ok, \
            f"FAIL: Video results not detected. URL={url}"

        take_screenshot(browser_page, "nav_video_results_confirmed")
        print("  ✓ Video results are visible")

    finally:
        overlay.close()


@then("I should see web results on the page")
def should_see_web_results(browser_page):
    """
    Verify that the All (web) tab is active by confirming standard
    organic result headings (<h3>) are present in the #search container.
    """
    overlay = TestOverlay("Verifying web results", "default")
    overlay.show()

    try:
        overlay.update_step("Checking for organic web result headings")

        browser_page.wait_for_selector(WEB_RESULT_SELECTOR, state="visible", timeout=10_000)
        count = browser_page.locator(WEB_RESULT_SELECTOR).count()

        assert count > 0, \
            "FAIL: No organic web result headings (<h3>) found on the page"

        take_screenshot(browser_page, "nav_web_results_confirmed")
        print(f"  ✓ Web results visible — {count} headings found")

    finally:
        overlay.close()


# ── URL assertion steps ───────────────────────────────────────────────────────

@then(parsers.parse('the URL should contain "{param_a}" or "{param_b}"'))
def url_contains_either(browser_page, param_a, param_b):
    """
    Assert that the current URL contains at least one of the two
    given substrings.

    Used to handle Google's two URL formats for each tab:
      - Old format:  ?tbm=isch  (Images), ?tbm=nws (News), ?tbm=vid (Videos)
      - New format:  ?udm=2     (Images), ?udm=14  (News), ?udm=7   (Videos)

    Parameters
    ----------
    param_a : str   First accepted URL substring (e.g. "tbm=isch").
    param_b : str   Second accepted URL substring (e.g. "udm=2").
    """
    current_url = browser_page.url
    assert param_a in current_url or param_b in current_url, (
        f"FAIL: Expected URL to contain '{param_a}' or '{param_b}', "
        f"but got: {current_url}"
    )
    print(f"  ✓ URL confirmed — contains '{param_a}' or '{param_b}'")


@then('the URL should not contain "tbm="')
def url_not_contain_tbm(browser_page):
    """
    Assert that the current URL does NOT have a ?tbm= parameter,
    which confirms we are back on the 'All' (web) results tab.
    """
    current_url = browser_page.url
    assert "tbm=" not in current_url, \
        f"FAIL: URL still contains 'tbm=' — not on the 'All' tab. URL: {current_url}"
    print("  ✓ URL confirmed — 'tbm=' not present (on All tab)")
