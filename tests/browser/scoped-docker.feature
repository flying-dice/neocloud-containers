# Stories: requirements/stories/025-use-containers-on-neocloud.md
# Scope: requirements/designs/003-neocloud-migration.md
Feature: Browse and inspect the containers assigned to this deployment
  As a Containers operator
  I want to use my application access code to see scoped metadata
  So that I can check a container without giving the browser Docker credentials

  Scenario: Unlock and lock scoped Docker inventory
    Given the packaged Containers app is mounted at /apps/containers without a trailing slash
    When I enter a wrong code and then the correct code
    Then I see the refusal first and only the scoped inventory after successful authentication
    When I inspect a container
    Then I see its read-only metadata and unavailable actions have an explanation
    When I lock the inventory or reload the page
    Then the protected metadata and the submitted code are cleared

  Scenario: Navigate between containers and details
    Given a wide or compact touch-enabled browser
    When I open a container with a long image name
    Then the list and inspector coexist on wide screens and a back action restores the compact list
    And the viewport does not scroll horizontally

  Scenario: Recover from a Docker refusal
    Given my application access code is valid and Docker is unreachable
    When I unlock Docker
    Then loading and provider refusal are distinct from an empty inventory
    When I retry after Docker recovers
    Then the scoped list is shown
