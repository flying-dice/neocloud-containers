<script>
  import { UIMenu, UIMenuAction } from '../node_modules/uikit-lit/dist/foundation/menu.js';
  import { app, can, lifecycle, perform, sectionLabel, setView, showList } from './containers.svelte.js';
  import { facts, isUp, logLine, look, stackOf, stackTitle } from './container.js';

  let record = $derived(app.detail);
  let busy = $derived(!!app.busy);
  const views = ['logs', 'details'];
  const segments = [{ title: 'Logs' }, { title: 'Details' }];

  const moreMenu = current => new UIMenu({
    children: [
      new UIMenuAction({ title: isUp(current) ? 'Stop' : 'Start', image: isUp(current) ? 'stop' : 'play.fill',
        handler: () => perform(current.id, isUp(current) ? 'stop' : 'start') }),
      new UIMenuAction({ title: 'Restart', image: 'arrow.clockwise', handler: () => perform(current.id, 'restart') }),
    ],
  });
</script>

<section id="inspector" class="ui-workspace-detail ui-workspace-pane" aria-labelledby="inspector-title" data-testid="inspector"
  inert={app.primaryOpen}>
  <button id="back" class="ui-toolbar-back ui-workspace-detail-back" type="button" aria-label={'Back to ' + sectionLabel()}
    data-testid="back-to-containers" onclick={() => showList()}>
    <ui-image-view image="chevron.backward" point-size="17" symbol-weight="semibold" aria-hidden="true"></ui-image-view>
    <span>{sectionLabel()}</span>
  </button>
  <header class="ui-title-bar">
    <h2 id="inspector-title" class="ui-title-bar-title" tabindex="-1">Container</h2>
    {#if record && lifecycle()}
      <ui-button class="ui-toolbar-icon ui-toolbar-icon--glass" configuration="plain" image="ellipsis" aria-label="More for container"
        shows-menu-as-primary-action menu={moreMenu(record)} disabled={busy} data-testid="detail-more"></ui-button>
    {/if}
  </header>
  <div class="ui-workspace-scroll ui-detail-stack">
    {#if !record}
      <ui-content-unavailable-view layout="compact" heading-level="3" data-testid="inspect-status" role="status"
        configuration={app.selection && app.detailStatus === 'Loading container…' ? 'loading' : 'empty'} image="cube"
        text={app.selection ? (app.detailStatus === 'Loading container…' ? 'Loading Container' : 'Container Unavailable') : 'No Container Selected'}
        secondary-text={app.selection ? app.detailStatus : 'Select a container to inspect it.'}></ui-content-unavailable-view>
    {:else}
      {@const { label, tone, badge } = look(record)}
      {@const stack = stackOf(record)}
      <header class="ui-inspector-header">
        <ui-icon-tile image="cube.fill" point-size="28"></ui-icon-tile>
        <div class="ui-list-content">
          <h3 class="ui-inspector-header-title">{record.name}</h3>
          <p class="ui-list-footnote ui-list-secondary ui-mono"><span>{record.image || 'Image unavailable'}</span></p>
          {#if stack}
            <p class="ui-list-footnote ui-list-secondary" data-testid="detail-stack">
              <ui-image-view image="square.stack.3d.up" point-size="12" tint-color="currentColor" aria-hidden="true"></ui-image-view>
              <span>{stackTitle(stack)}</span>
            </p>
          {/if}
        </div>
        <span class="ui-pill" data-tone={tone} data-testid="detail-state">
          {#if app.busy === record.id}
            <ui-activity-indicator-view indicator-style="medium"></ui-activity-indicator-view>
          {:else}
            <ui-image-view image={badge} point-size="12" tint-color="currentColor" aria-hidden="true"></ui-image-view>
          {/if}{label}
        </span>
      </header>
      {#if lifecycle()}
        <div class="ui-action-bar" data-testid="actions">
          <button class="ui-action-button" type="button" disabled={busy} data-testid="action-toggle"
            onclick={() => perform(record.id, isUp(record) ? 'stop' : 'start')}>
            <ui-image-view image={isUp(record) ? 'stop' : 'play.fill'} point-size="15" tint-color="currentColor" aria-hidden="true"></ui-image-view>
            {isUp(record) ? 'Stop' : 'Start'}
          </button>
          {#if can('restart')}
            <button class="ui-action-button" type="button" disabled={busy || !isUp(record)} data-testid="action-restart"
              onclick={() => perform(record.id, 'restart')}>
              <ui-image-view image="arrow.clockwise" point-size="15" tint-color="currentColor" aria-hidden="true"></ui-image-view>
              Restart
            </button>
          {/if}
        </div>
      {:else}
        <p class="ui-section-footer" data-testid="read-only-note">This scoped Docker connection is read-only. Container controls are unavailable.</p>
      {/if}
      {#if app.actionError}<p class="ui-section-footer ui-section-footer--error" role="alert" data-testid="action-error">{app.actionError}</p>{/if}
      <ui-segmented-control class="ui-segmented-control--capsule" items={segments} selectedSegmentIndex={views.indexOf(app.view)} aria-label="Inspector views"
        data-testid="inspector-views" onvalueChanged={event => setView(views[event.target.selectedSegmentIndex])}></ui-segmented-control>
      {#if app.view === 'logs'}
        {#if can('logs')}
          <section class="ui-section logs" aria-labelledby="logs-title">
            <div class="logs-heading">
              <h4 id="logs-title" class="ui-section-header">Recent output</h4>
              {#if isUp(record)}
                <span class="ui-list-footnote ui-list-state" data-tone="green" data-testid="logs-live">
                  <ui-image-view image="circle.fill" point-size="9" tint-color="currentColor" aria-hidden="true"></ui-image-view><span>Live</span>
                </span>
              {/if}
            </div>
            {#if app.logs?.length}
              <pre class="ui-console" data-testid="logs">{#each app.logs as line, index (index)}{@const part = logLine(line)}{#if part.level}<span data-tone="gray">{part.time}</span> <span data-tone={part.tone}>{part.level}</span>{part.text}{:else}{part.text}{/if}{'\n'}{/each}</pre>
            {:else if app.logs}
              <p class="ui-section-footer" data-testid="logs">This container hasn’t written anything.</p>
            {:else}
              <p class="ui-section-footer" role="status" data-testid="logs">{app.logsError || 'Reading the container’s output…'}</p>
            {/if}
            {#if app.logs && !isUp(record)}<p class="ui-section-footer">{label}. These are its last lines.</p>{/if}
            {#if app.logs && app.logsError}<p class="ui-section-footer ui-section-footer--error" role="alert">{app.logsError}</p>{/if}
          </section>
        {:else}
          <p class="ui-section-footer" data-testid="logs-unavailable">Logs are unavailable with this Docker provider.</p>
        {/if}
      {:else}
        <div class="ui-detail-stack details" data-testid="container-details">
          {#each facts(record) as [title, rows] (title)}
            <section class="ui-section" aria-label={title}>
              <h4 class="ui-section-header">{title}</h4>
              <dl class="ui-list ui-list--inset-grouped">
                {#each rows as [name, value, mono] (name)}
                  <div class="ui-list-row ui-list-row--value">
                    <dt class="ui-list-key">{name}</dt>
                    <dd class="ui-list-value" class:ui-list-value--mono={mono}>{value}</dd>
                  </div>
                {/each}
              </dl>
            </section>
          {/each}
        </div>
      {/if}
    {/if}
  </div>
</section>
