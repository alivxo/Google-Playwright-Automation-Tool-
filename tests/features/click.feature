# ============================================================
# tests/features/click.feature
#
# PURPOSE: Describe Google CLICK interactions in plain English
#          using the Gherkin language (Given / When / Then).
#
# HOW TO RUN JUST THESE BDD TESTS:
#   pytest tests/step_defs/test_click_bdd.py -v
# ============================================================

Feature: Google Click Interactions
  As a user on Google
  I want to click interactive elements on the page
  So that I can navigate to different sections of Google

  # ── Scenario 1 ────────────────────────────────────────────
  Scenario: Clicking the Google logo returns to the homepage
    Given I have searched for "test query" on Google
    When I click the Google logo
    Then I should be on the Google homepage
    And the URL should not contain "search"

  # ── Scenario 2 ────────────────────────────────────────────
  Scenario: Clicking the Images link opens Google Images
    Given I am on the Google homepage
    When I click the Images navigation link
    Then I should be on the Google Images page

  # ── Scenario 3 ────────────────────────────────────────────
  Scenario: Clicking the first search result navigates away from Google
    Given I am on the Google homepage
    When I search for "Python official documentation"
    And I click the first search result
    Then I should be on an external website

  # ── Scenario 4 ────────────────────────────────────────────
  Scenario: I'm Feeling Lucky skips the results page
    Given I am on the Google homepage
    When I type "Python docs" into the search box
    And I press Tab to reveal the search buttons
    And I click the I'm Feeling Lucky button
    Then I should not be on the Google search results page
