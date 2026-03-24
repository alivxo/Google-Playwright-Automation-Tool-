# ============================================================
# tests/step_defs/test_search_bdd.py
#
# PURPOSE: Step definitions for tests/features/search.feature.
#
# WHAT IS A STEP DEFINITION?
#   Each "Given / When / Then" line in the .feature file must
#   have a matching Python function here.  pytest-bdd connects
#   them automatically by matching the text.
#
# HOW TO RUN:
#   pytest tests/step_defs/test_search_bdd.py -v
#
# BEGINNER TIP:
#   The `browser_page` fixture is defined in tests/conftest.py.
#   pytest-bdd shares ALL pytest fixtures, so we get the same
#   browser setup here for free — no duplication needed.
# ============================================================

import time
import pytest
from pytest_bdd import scenarios, given, when, then, parsers

from utils.browser_helper import take_screenshot, is_element_visible
from config.settings import BASE_URL

# ── Link this file to the feature file ────────────────────────────────────────
# `scenarios()` registers every scenario in the .feature file as a pytest test.
scenarios("../features/search.feature")


# ── Selectors (same as test_search.py for consistency) ────────────────────────
SEARCH_BOX      = 'textarea[name="q"]'
RESULTS_WRAPPER = "#search"
RESULT_LINKS    = "h3"


# ══════════════════════════════════════════════════════════════════════════════
# GIVEN steps  — set up the starting state
# ══════════════════════════════════════════════════════════════════════════════

@given("I am on the Google homepage")
def on_google_homepage(browser_page):
    """
    The browser_page fixture (conftest.py) already navigates to BASE_URL
    before handing us the page, so there is nothing extra to do here.
    We just confirm the page loaded correctly.
    """
    assert browser_page.url.startswith("https://www.google.com"), \
        f"Expected Google homepage but got: {browser_page.url}"


# ══════════════════════════════════════════════════════════════════════════════
# WHEN steps  — describe the action the user takes
# ══════════════════════════════════════════════════════════════════════════════

@when(parsers.parse('I type "{query}" into the search box'))
def type_into_search_box(browser_page, query):
    """Click the search box and type the given query character by character."""
    search_input = browser_page.locator(SEARCH_BOX)
    search_input.click()
    search_input.type(query, delay=80)   # 80 ms per key — realistic typing speed
    take_screenshot(browser_page, f"bdd_search_typed_{query[:20].replace(' ','_')}")


@when("I press Enter to submit the search")
def press_enter(browser_page):
    """Press the Enter key to submit whatever is in the search box."""
    browser_page.keyboard.press("Enter")
    # Wait for the results wrapper to confirm we landed on the results page
    browser_page.wait_for_selector(RESULTS_WRAPPER, state="visible")


@when("I press Tab to reveal the search buttons")
def press_tab_for_buttons(browser_page):
    """
    Google hides the search buttons until focus moves away from the input.
    Pressing Tab shifts focus and animates the buttons into view.
    """
    browser_page.keyboard.press("Tab")
    time.sleep(0.5)   # Wait for the button animation


@when("I click the Google Search button")
def click_search_button(browser_page):
    """
    Locate and click the 'Google Search' submit button.
    Falls back to pressing Enter if the button is not reachable.
    """
    search_btn = browser_page.get_by_role("button", name="Google Search")

    if search_btn.is_visible(timeout=3_000):
        search_btn.click()
    else:
        # Some Google regions / layouts don't expose the button — use Enter instead
        browser_page.locator(SEARCH_BOX).press("Enter")

    browser_page.wait_for_selector(RESULTS_WRAPPER, state="visible")


@when("I wait for autocomplete to respond")
def wait_for_autocomplete(browser_page):
    """Pause long enough for Google's AJAX autocomplete request to return."""
    time.sleep(1.5)


# ══════════════════════════════════════════════════════════════════════════════
# THEN steps  — assert the expected outcome
# ══════════════════════════════════════════════════════════════════════════════

@then("the search box should be visible")
def search_box_visible(browser_page):
    """Assert that the main search textarea is visible on the page."""
    assert browser_page.locator(SEARCH_BOX).is_visible(), \
        "FAIL: Search box is not visible on the Google homepage"
    take_screenshot(browser_page, "bdd_search_box_visible")


@then(parsers.parse('the page title should contain "{text}"'))
def page_title_contains(browser_page, text):
    """Assert that the browser tab title includes the expected text."""
    title = browser_page.title()
    assert text in title, \
        f"FAIL: Expected '{text}' in page title, but got: '{title}'"


@then("I should see search results on the page")
def should_see_results(browser_page):
    """Assert that at least one result heading (<h3>) is visible."""
    count = browser_page.locator(RESULT_LINKS).count()
    assert count > 0, \
        "FAIL: No result headings (<h3>) found on the search results page"
    take_screenshot(browser_page, "bdd_search_results_visible")


@then("the URL should contain \"search\"")
def url_contains_search(browser_page):
    """Assert the current URL is a Google search-results URL."""
    current_url = browser_page.url
    assert "search" in current_url, \
        f"FAIL: Expected a search URL but got: {current_url}"


@then("autocomplete suggestions should be visible")
def autocomplete_visible(browser_page):
    """Assert that the autocomplete dropdown appeared after typing."""
    suggestions_visible = is_element_visible(browser_page, 'ul[role="listbox"]')

    # Google uses different selectors in some regions — try a fallback
    if not suggestions_visible:
        suggestions_visible = is_element_visible(browser_page, "[role='option']")

    assert suggestions_visible, \
        "FAIL: Autocomplete suggestion dropdown did not appear after typing"

    take_screenshot(browser_page, "bdd_autocomplete_visible")
