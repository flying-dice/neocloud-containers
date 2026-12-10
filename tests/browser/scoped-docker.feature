# Stories: requirements/stories/025-use-containers-on-neocloud.md
# Scope: requirements/designs/003-neocloud-migration.md
Feature: Browse and inspect the containers assigned to this deployment
  As a Containers operator
  I want to open the workspace and see scoped metadata
  So that I can check a container without giving the browser Docker credentials

  Scenario: Open scoped Docker inventory directly
    Given the packaged Containers app is mounted at /apps/containers without a trailing slash
    When I open or reload it
    Then the scoped inventory appears without an access code or a Lock Docker action
    When I inspect a container
    Then I see its read-only metadata and unavailable actions have an explanation

  Scenario: Navigate between containers and details
    Given a wide or compact touch-enabled browser
    When I open a container with a long image name
    Then the list and inspector coexist on wide screens and a back action restores the compact list
    And the viewport does not scroll horizontally

  Scenario: Recover from a Docker refusal
    Given Docker is unreachable
    When I open Containers
    Then loading and provider refusal are distinct from an empty inventory
    When I retry after Docker recovers
    Then the scoped list is shown

  Scenario: Keep the boundaries around Docker and recipes
    Given the Containers workspace is open
    Then recipe mutations require the workspace request header
    And requests to change Docker state are refused
    And the compatibility Docker API still requires its configured bearer
