# ============================================================
# tests/step_defs/test_click_bdd.py
#
# PURPOSE: Step definitions for tests/features/click.feature.
#
# HOW TO RUN:
#   pytest tests/step_defs/test_click_bdd.py -v
#
# NOTE: Steps already defined in test_search_bdd.py (e.g.
#       "I am on the Google homepage") are shared automatically
#       by pytest-bdd — no need to re-define them here.
# ============================================================

import time
import pytest
from pytest_bdd import scenarios, given, when, then, parsers

from utils.browser_helper import take_screenshot, is_element_visible
from config.settings import BASE_URL

# ── Link to the click feature file ────────────────────────────────────────────
scenarios("../features/click.feature")


# ── Selectors ─────────────────────────────────────────────────────────────────
SEARCH_BOX   = 'textarea[name="q"]'
GOOGLE_LOGO  = 'img[alt="Google"]'
IMAGES_LINK  = 'a[href*="imghp"]'
RESULT_LINKS = "#search h3"
LUCKY_BTN    = 'input[name="btnI"]'


# ══════════════════════════════════════════════════════════════════════════════
# GIVEN steps
# ══════════════════════════════════════════════════════════════════════════════

@given("I am on the Google homepage")
def on_google_homepage(browser_page):
    """browser_page fixture already navigates to Google — just verify."""
    assert browser_page.url.startswith("https://www.google.com"), \
        f"Expected Google homepage but got: {browser_page.url}"


@given(parsers.parse('I have searched for "{query}" on Google'))
def have_searched(browser_page, query):
    """
    Perform a quick search so we arrive on the results page.
    Used when a scenario needs to start from the results page
    rather than the homepage.
    """
    search_input = browser_page.locator(SEARCH_BOX)
    search_input.click()
    search_input.type(query, delay=60)
    browser_page.keyboard.press("Enter")
    browser_page.wait_for_selector("#search", state="visible")
    take_screenshot(browser_page, "bdd_click_on_results_page")


# ══════════════════════════════════════════════════════════════════════════════
# WHEN steps
# ══════════════════════════════════════════════════════════════════════════════

@when("I click the Google logo")
def click_google_logo(browser_page):
    """Locate the Google logo on the results page and click it."""
    logo = browser_page.locator(GOOGLE_LOGO).first
    assert logo.is_visible(), "FAIL: Google logo not visible on the results page"
    logo.click()
    browser_page.wait_for_url("https://www.google.com/**", wait_until="domcontentloaded")


@when("I click the Images navigation link")
def click_images_link(browser_page):
    """Locate the 'Images' nav link and click it."""
    images_link = browser_page.locator(IMAGES_LINK).first

    if not images_link.is_visible(timeout=3_000):
        images_link = browser_page.get_by_role("link", name="Images")

    assert images_link.is_visible(), "FAIL: 'Images' link not visible on homepage"
    images_link.click()
    browser_page.wait_for_load_state("domcontentloaded")
    time.sleep(1)


@when(parsers.parse('I search for "{query}"'))
def search_for(browser_page, query):
    """Type a query and press Enter — a reusable 'full search' step."""
    search_input = browser_page.locator(SEARCH_BOX)
    search_input.click()
    search_input.type(query, delay=70)
    browser_page.keyboard.press("Enter")
    browser_page.wait_for_selector("#search", state="visible")
    take_screenshot(browser_page, f"bdd_click_searched_{query[:20].replace(' ','_')}")


@when("I click the first search result")
def click_first_result(browser_page):
    """Locate and click the first organic result heading (<h3>)."""
    first_result = browser_page.locator(RESULT_LINKS).first
    assert first_result.is_visible(), "FAIL: No result headings found after search"

    result_text = first_result.inner_text()
    print(f"  → Clicking first result: '{result_text}'")
    take_screenshot(browser_page, "bdd_click_before_result_click")

    first_result.click()
    browser_page.wait_for_load_state("domcontentloaded", timeout=15_000)
    time.sleep(1)


@when(parsers.parse('I type "{query}" into the search box'))
def type_into_search_box(browser_page, query):
    """Click the search box and type the query."""
    search_input = browser_page.locator(SEARCH_BOX)
    search_input.click()
    search_input.type(query, delay=80)


@when("I press Tab to reveal the search buttons")
def press_tab_for_buttons(browser_page):
    """Tab away from the search box so the submit buttons animate into view."""
    browser_page.keyboard.press("Tab")
    time.sleep(0.8)


@when("I click the I'm Feeling Lucky button")
def click_feeling_lucky(browser_page):
    """Locate and click the 'I'm Feeling Lucky' button, skipping if unavailable."""
    lucky_btn = browser_page.get_by_role("button", name="I'm Feeling Lucky")

    if not lucky_btn.is_visible(timeout=3_000):
        lucky_btn = browser_page.locator(LUCKY_BTN)

    if not lucky_btn.is_visible(timeout=3_000):
        pytest.skip("'I'm Feeling Lucky' button not visible — skipping scenario")

    lucky_btn.click()
    browser_page.wait_for_load_state("domcontentloaded", timeout=20_000)
    time.sleep(1.5)


# ══════════════════════════════════════════════════════════════════════════════
# THEN steps
# ══════════════════════════════════════════════════════════════════════════════

@then("I should be on the Google homepage")
def should_be_on_homepage(browser_page):
    """Confirm the search box is visible — the hallmark of the Google homepage."""
    assert browser_page.locator(SEARCH_BOX).is_visible(), \
        "FAIL: Search box not visible — not on the Google homepage"
    take_screenshot(browser_page, "bdd_click_back_on_homepage")


@then('the URL should not contain "search"')
def url_not_search(browser_page):
    """Confirm the current URL is NOT a search-results URL."""
    assert "search" not in browser_page.url, \
        f"FAIL: Still on a search page. URL: {browser_page.url}"


@then("I should be on the Google Images page")
def should_be_on_images(browser_page):
    """Confirm we navigated to Google Images."""
    url   = browser_page.url
    title = browser_page.title()
    assert "imghp" in url or "images" in url.lower() or "Images" in title, \
        f"FAIL: Did not reach Google Images. URL={url}, Title={title}"
    take_screenshot(browser_page, "bdd_click_google_images")


@then("I should be on an external website")
def should_be_on_external_site(browser_page):
    """Confirm we navigated away from google.com to an external page."""
    new_url = browser_page.url
    assert "google.com" not in new_url, \
        f"FAIL: Still on Google after clicking result. URL: {new_url}"
    take_screenshot(browser_page, "bdd_click_external_page")


@then("I should not be on the Google search results page")
def should_not_be_on_results(browser_page):
    """Confirm 'I'm Feeling Lucky' redirected us away from the search results."""
    final_url = browser_page.url
    assert "google.com/search" not in final_url, \
        "FAIL: 'I'm Feeling Lucky' did not redirect away from search results"
    take_screenshot(browser_page, "bdd_click_feeling_lucky_result")
