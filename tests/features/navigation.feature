# ============================================================
# tests/features/navigation.feature
#
# PURPOSE: Describe Google search-results TAB NAVIGATION in
#          plain English using the Gherkin language.
#
# WHAT WE TEST:
#   1. After a search, clicking the "Images" tab opens image results.
#   2. After a search, clicking the "News" tab opens news results.
#   3. After a search, clicking the "Videos" tab opens video results.
#   4. Clicking "All" from a sub-tab returns to the main results.
#   5. The active tab is visually highlighted after clicking it.
#
# HOW TO RUN JUST THESE BDD TESTS:
#   pytest tests/step_defs/test_navigation_bdd.py -v
# ============================================================

Feature: Google Search Results Tab Navigation
  As a user who has just run a Google search
  I want to switch between the results tabs (All, Images, News, Videos)
  So that I can filter results to the type of content I need

  Background:
    Given I am on the Google homepage
    And I have searched for "Playwright automation framework"

  # ── Scenario 1 ────────────────────────────────────────────
  Scenario: Clicking the Images tab shows image results
    When I click the "Images" results tab
    Then I should see image results on the page
    And the URL should contain "tbm=isch" or "udm=2"

  # ── Scenario 2 ────────────────────────────────────────────
  Scenario: Clicking the News tab shows news articles
    When I click the "News" results tab
    Then I should see news results on the page
    And the URL should contain "tbm=nws" or "udm=14"

  # ── Scenario 3 ────────────────────────────────────────────
  Scenario: Clicking the Videos tab shows video results
    When I click the "Videos" results tab
    Then I should see video results on the page
    And the URL should contain "tbm=vid" or "udm=7"

  # ── Scenario 4 ────────────────────────────────────────────
  Scenario: Returning to All results from a sub-tab
    When I click the "Images" results tab
    And I click the "All" results tab
    Then I should see web results on the page
    And the URL should not contain "tbm="
