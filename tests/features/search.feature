# ============================================================
# tests/features/search.feature
#
# PURPOSE: Describe Google SEARCH behaviour in plain English
#          using the Gherkin language (Given / When / Then).
#
# WHAT IS GHERKIN?
#   Gherkin is the human-readable language used by Cucumber and
#   pytest-bdd.  Business stakeholders can read and write these
#   files without knowing Python.
#
# HOW TO RUN JUST THESE BDD TESTS:
#   pytest tests/step_defs/test_search_bdd.py -v
# ============================================================

Feature: Google Search
  As a user browsing the web
  I want to use Google's search functionality
  So that I can find information quickly and accurately

  # ── Scenario 1 ────────────────────────────────────────────
  Scenario: Search box is visible on the homepage
    Given I am on the Google homepage
    Then the search box should be visible
    And the page title should contain "Google"

  # ── Scenario 2 ────────────────────────────────────────────
  Scenario: Searching with the Enter key returns results
    Given I am on the Google homepage
    When I type "Playwright Python automation" into the search box
    And I press Enter to submit the search
    Then I should see search results on the page
    And the URL should contain "search"

  # ── Scenario 3 ────────────────────────────────────────────
  Scenario: Searching with the Search button returns results
    Given I am on the Google homepage
    When I type "Python testing best practices" into the search box
    And I press Tab to reveal the search buttons
    And I click the Google Search button
    Then I should see search results on the page

  # ── Scenario 4 ────────────────────────────────────────────
  Scenario: Autocomplete suggestions appear while typing
    Given I am on the Google homepage
    When I type "playwright" into the search box
    And I wait for autocomplete to respond
    Then autocomplete suggestions should be visible
