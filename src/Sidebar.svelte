<script>
  import { app, can, choose, containers, dockerPlace, placeCount, places, scopeLabel, setPrimaryOpen, stacks } from './containers.svelte.js';
  import { openConnect } from './docker-sheets.svelte.js';
</script>

{#snippet place(key, label, symbol, count, current, onclick, testid)}
  <li>
    <button class="ui-list-row ui-list-row--sidebar" type="button" aria-current={current} data-testid={testid} {onclick}>
      <span class="ui-list-media"><ui-image-view image={symbol} point-size="17" tint-color="currentColor" aria-hidden="true"></ui-image-view></span>
      <span class="ui-list-title">{label}</span>
      <span class="ui-list-secondary">{count}</span>
      <ui-image-view class="ui-list-chevron ui-workspace-compact-accessory" image="chevron.forward" point-size="13"
        symbol-weight="semibold" tint-color="currentColor" aria-hidden="true"></ui-image-view>
    </button>
  </li>
{/snippet}

<aside class="ui-workspace-primary ui-workspace-pane" id="sidebar" aria-label="Containers sidebar" data-testid="sidebar">
  <header class="ui-title-bar">
    <button id="sidebar-close" class="ui-toolbar-icon ui-toolbar-icon--glass ui-workspace-primary-back ui-workspace-compact-toggle"
      type="button" aria-label="Close sidebar" data-testid="sidebar-close" onclick={() => setPrimaryOpen(false)}>
      <ui-image-view image="chevron.backward" point-size="17" symbol-weight="semibold" aria-hidden="true"></ui-image-view>
    </button>
    <ui-icon-tile image="cube.fill"></ui-icon-tile>
    <h2 id="sidebar-title" class="ui-title-bar-title ui-title-bar-title--inline" tabindex="-1" data-testid="sidebar-title">Containers</h2>
  </header>
  <nav class="ui-workspace-scroll ui-sidebar-content" aria-label="Sections">
    <!-- The card's two groups of places, the Kit's hairline between them (a grouped-media list's separator) -->
    <ul class="ui-list ui-list--grouped-media places" role="none">
      <li class="place-group" role="none">
        <ul class="ui-list ui-list--spaced">
          {@render place('containers', 'All Containers', 'tray', app.rows ? containers().length : '',
            app.section === 'containers' && !app.stack, () => choose('containers'), 'nav-containers')}
        </ul>
        {#if stacks().length}
          <section class="ui-section stacks" aria-labelledby="stacks-title">
            <h3 id="stacks-title" class="ui-section-header ui-list-secondary">Compose Stacks</h3>
            <ul class="ui-list ui-list--spaced">
              {#each stacks() as stack (stack.name)}
                {@render place('stack', stack.title, 'square.stack.3d.up', stack.size, app.section === 'containers' && app.stack === stack.name,
                  () => choose('containers', stack.name), 'nav-stack-' + stack.name)}
              {/each}
            </ul>
          </section>
        {/if}
      </li>
      <li class="place-group" role="none">
        <ul class="ui-list ui-list--spaced">
          {#each places as option (option.key)}
            {@render place(option.key, option.label, option.symbol, placeCount(option.key), app.section === option.key,
              () => choose(option.key), 'nav-' + option.key)}
          {/each}
        </ul>
      </li>
    </ul>
  </nav>
  <footer class="docker" data-testid="docker">
    <p class="ui-list-footnote ui-list-secondary">
      <ui-image-view image="desktopcomputer" point-size="13" tint-color="currentColor" aria-hidden="true"></ui-image-view>
      <span data-testid="docker-in-use">Docker on {dockerPlace()}</span>
    </p>
    {#if can('connect')}
      <button class="ui-toolbar-back ui-toolbar-back--footnote" type="button" data-testid="choose-docker" onclick={event => openConnect(event.currentTarget)}>
        <span>Choose Another Docker…</span>
      </button>
    {:else}
      <p id="scope" class="ui-list-footnote ui-list-secondary"><span>{scopeLabel()}</span></p>
    {/if}
  </footer>
</aside>
