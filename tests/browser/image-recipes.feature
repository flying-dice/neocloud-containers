# Story: requirements/stories/014-build-from-recipes.md
# Scope: requirements/designs/003-neocloud-migration.md
Feature: Keep image recipes
  As a person who builds Docker images
  I want to store and edit Dockerfiles in Containers
  So that I can find them independently of Docker availability

  Scenario: Create, edit, reload and remove a recipe
    Given I can open Recipes while Docker is locked
    When I add a recipe and edit its Dockerfile
    Then I see the saved changes after reloading
    When I cancel and then confirm removal
    Then only the confirmation removes the recipe

  Scenario: Keep a draft after a canonical name conflict
    Given I saved a recipe named alpine
    When I attempt to save docker.io/library/alpine:latest
    Then the equivalent image name is refused beside the field and the entire draft is retained
    When I correct the name and try again
    Then the draft becomes a second recipe

  Scenario: Discard a draft after a save refusal
    Given the recipe service refuses a new recipe temporarily
    When I submit a valid image name and Dockerfile
    Then the service error is shown and both fields retain their values
    When I confirm discarding the draft
    Then no recipe is created
