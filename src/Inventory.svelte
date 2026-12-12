<script>
  import {
    app, can, dockerPlace, lifecycle, open, places, refresh, search, sectionLabel, setPrimaryOpen, showsContainers, summary, toggle, visible,
  } from './containers.svelte.js';
  import { editRecipe, openRecipe, recipes, reloadRecipes } from './recipes.svelte.js';
  import { openCreate } from './docker-sheets.svelte.js';
  import { detailLine, isUp, look } from './container.js';

  let rows = $derived(visible());
  let place = $derived(places.find(option => option.key === app.section));
</script>

{#snippet add()}
  {#if app.section === 'recipes'}
    <button id="new-recipe" class="ui-toolbar-icon ui-toolbar-icon--glass" type="button" aria-label="New recipe" data-testid="new-recipe"
      onclick={event => openRecipe(null, event.currentTarget)}>
      <ui-image-view image="plus" point-size="19" aria-hidden="true"></ui-image-view>
    </button>
  {:else if showsContainers() && app.rows && can('create')}
    <button id="new-container" class="ui-toolbar-icon ui-toolbar-icon--glass" type="button" aria-label="New Container"
      data-testid="new-container" onclick={event => openCreate(event.currentTarget)}>
      <ui-image-view image="plus" point-size="19" aria-hidden="true"></ui-image-view>
    </button>
  {/if}
{/snippet}

<section id="inventory" class="ui-workspace-list ui-workspace-pane" aria-labelledby="inventory-title" data-testid="inventory"
  inert={app.primaryOpen}>
  <header class="ui-title-bar">
    <h1 id="inventory-title" class="ui-title-bar-title" tabindex="-1">{showsContainers() ? 'Containers' : place.label}</h1>
    {#if app.compact}<div class="ui-title-bar-actions">{@render add()}</div>{/if}
  </header>
  <div class="place-bar">
    {#if app.wide}
      <span class="ui-toolbar-back" data-testid="section-label">
        <ui-image-view image="sidebar.left" point-size="17" aria-hidden="true"></ui-image-view><span>{sectionLabel()}</span>
      </span>
    {:else}
      <button id="sidebar-toggle" class="ui-toolbar-back ui-workspace-toggle" type="button" aria-controls="sidebar"
        aria-expanded={app.primaryOpen} aria-label={sectionLabel() + ', open sidebar'} data-testid="sidebar-toggle"
        onclick={() => setPrimaryOpen(true)}>
        <ui-image-view image="sidebar.left" point-size="17" aria-hidden="true"></ui-image-view><span>{sectionLabel()}</span>
      </button>
    {/if}
    {#if app.compact && app.health}
      <span class="ui-list-footnote ui-list-secondary" data-testid="docker-place">
        <ui-image-view image="desktopcomputer" point-size="15" tint-color="currentColor" aria-hidden="true"></ui-image-view>
        <span>{dockerPlace()}</span>
      </span>
    {:else if !app.compact}
      {@render add()}
    {/if}
  </div>

  {#if showsContainers()}
    {#if !app.rows}
      <div class="ui-workspace-scroll">
        <ui-content-unavailable-view layout="compact" heading-level="2" data-testid="docker-status" role="status"
          configuration={app.status?.kind === 'loading' ? 'loading' : 'empty'} image="exclamationmark.triangle"
          text={app.status?.title} secondary-text={app.status?.message}>
          {#if app.status?.kind !== 'loading'}
            <ui-button configuration="filled" title="Refresh" data-testid="refresh-docker" onprimaryActionTriggered={() => refresh()}></ui-button>
          {/if}
        </ui-content-unavailable-view>
      </div>
    {:else}
      <div class="ui-list-header">
        <ui-search-text-field appearance="grouped" placeholder="Find a container" accessibility-label="Find a container"
          clear-button-mode="whileEditing" maxlength="200" text={app.query} data-testid="container-search"
          oneditingChanged={event => search(event.detail.text)}></ui-search-text-field>
      </div>
      <div class="ui-workspace-scroll ui-list-stack">
        <p class="ui-section-footer" role="status" data-testid="docker-status">{summary()}</p>
        {#if rows.length}
          <ul class="ui-list ui-list--grouped ui-list--grouped-media containers" aria-label="Containers" data-testid="container-list">
            {#each rows as record (record.id)}
              {@const { label, tone, badge } = look(record)}
              {@const line = detailLine(record)}
              <li class:ui-list-trailing={lifecycle() && !app.compact}>
                <button id={'row-' + record.id} class="ui-list-row ui-list-row--media" type="button"
                  aria-current={!app.compact && record.id === app.selection} data-testid="container-row" data-container={record.id}
                  onclick={() => open(record.id)}>
                  <ui-icon-tile image="cube"></ui-icon-tile>
                  <span class="ui-list-content">
                    <span class="ui-list-headline">
                      <span class="ui-list-title">{record.name}</span>
                      {#if app.compact}
                        <span class="ui-pill" data-tone={tone}>
                          <ui-image-view image={badge} point-size="12" tint-color="currentColor" aria-hidden="true"></ui-image-view>{label}
                        </span>
                      {/if}
                    </span>
                    <span class="ui-list-footnote ui-list-secondary ui-mono"><span>{record.image || 'Image unavailable'}</span></span>
                    {#if !app.compact}
                      <span class="ui-list-footnote ui-list-state" data-tone={tone}>
                        <ui-image-view image={badge} point-size="12" tint-color="currentColor" aria-hidden="true"></ui-image-view>
                        <span>{label}</span>
                      </span>
                    {/if}
                    {#if line}<span class="ui-list-subtitle ui-list-secondary">{line}</span>{/if}
                  </span>
                  <ui-image-view class="ui-list-accessory ui-list-chevron ui-workspace-compact-accessory" image="chevron.forward"
                    point-size="13" symbol-weight="semibold" tint-color="currentColor" aria-hidden="true"></ui-image-view>
                </button>
                {#if lifecycle() && !app.compact}
                  {#if app.busy === record.id}
                    <ui-activity-indicator-view class="ui-list-trailing-control" indicator-style="medium" data-testid="row-busy"></ui-activity-indicator-view>
                  {:else}
                    <ui-switch class="ui-list-trailing-control" isOn={isUp(record)} disabled={!!app.busy} aria-label={'Run ' + record.name}
                      data-testid="row-switch" onvalueChanged={event => toggle(record, event.detail.isOn)}></ui-switch>
                  {/if}
                {/if}
              </li>
            {/each}
          </ul>
        {:else if !app.query.trim()}
          <ui-content-unavailable-view layout="compact" heading-level="2" data-testid="empty" image="cube"
            text="No Containers" secondary-text="No containers in this Docker scope.">
            {#if can('create')}
              <ui-button configuration="filled" title="New Container" data-testid="empty-new-container"
                onprimaryActionTriggered={event => openCreate(event.currentTarget)}></ui-button>
            {:else}
              <ui-button configuration="filled" title="Refresh" onprimaryActionTriggered={() => refresh()}></ui-button>
            {/if}
          </ui-content-unavailable-view>
        {/if}
      </div>
    {/if}
  {:else if app.section === 'recipes'}
    <div class="ui-workspace-scroll ui-list-stack">
      <p class="ui-section-footer" role="status" data-testid="recipe-status">
        <span>{recipes.status}</span>
        {#if recipes.failed}
          <button class="ui-toolbar-back" type="button" data-testid="retry-recipes" onclick={() => reloadRecipes()}>Retry</button>
        {/if}
      </p>
      {#if recipes.list?.length}
        <ul class="ui-list ui-list--grouped ui-list--grouped-media" aria-label="Image recipes" data-testid="recipe-list">
          {#each recipes.list as recipe (recipe.id)}
            <li data-testid="recipe-row">
              <button class="ui-list-row ui-list-row--media" type="button" aria-label={'Edit ' + recipe.name} data-testid="edit-recipe"
                onclick={event => editRecipe(recipe, event.currentTarget)}>
                <ui-icon-tile image="doc.text"></ui-icon-tile>
                <span class="ui-list-content"><span class="ui-list-title">{recipe.name}</span>
                  <span class="ui-list-footnote ui-list-secondary"><span>Image recipe</span></span></span>
                <ui-image-view class="ui-list-accessory ui-list-chevron" image="chevron.forward" point-size="13" symbol-weight="semibold"
                  tint-color="currentColor" aria-hidden="true"></ui-image-view>
              </button>
            </li>
          {/each}
        </ul>
      {/if}
    </div>
  {:else if can(app.section)}
    <div class="ui-workspace-scroll ui-list-stack">
      {#if app.resources}
        <p class="ui-section-footer" role="status" data-testid="resource-status">
          {app.resources.length} {app.resources.length === 1 ? place.label.slice(0, -1).toLocaleLowerCase() : place.label.toLocaleLowerCase()}
        </p>
        <ul class="ui-list ui-list--grouped ui-list--grouped-media" aria-label={place.label} data-testid="resource-list">
          {#each app.resources as item (item.id ?? item.name)}
            <li class="ui-list-row ui-list-row--media">
              <ui-icon-tile image={place.symbol}></ui-icon-tile>
              <span class="ui-list-content"><span class="ui-list-title">{item.name}</span>
                {#if item.summary}<span class="ui-list-footnote ui-list-secondary"><span>{item.summary}</span></span>{/if}</span>
            </li>
          {/each}
        </ul>
      {:else}
        <ui-content-unavailable-view layout="compact" heading-level="2" role="status" data-testid="resource-status"
          configuration={app.resourcesError ? 'empty' : 'loading'} image={place.symbol}
          text={app.resourcesError ? place.label + ' Didn’t Load' : 'Loading ' + place.label}
          secondary-text={app.resourcesError}></ui-content-unavailable-view>
      {/if}
    </div>
  {:else}
    <div class="ui-workspace-scroll">
      <ui-content-unavailable-view layout="compact" heading-level="2" image={place.symbol} data-testid="unavailable-copy"
        text={place.label + ' Unavailable'} secondary-text={place.label + ' are unavailable with this Docker provider.'}>
      </ui-content-unavailable-view>
    </div>
  {/if}
</section>
