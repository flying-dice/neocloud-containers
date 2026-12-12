<script>
  import { UIMenu, UIMenuAction } from '../node_modules/uikit-lit/dist/foundation/menu.js';
  import { restartPolicies } from './container-form.js';
  import { addRow, create, createClosed, dismissCreate, formCheck, removeRow, sheets } from './docker-sheets.svelte.js';

  let form = $derived(sheets.form);
  let result = $derived(formCheck());
  const red = 'var(--fleet-red)';
  const protocols = [{ title: 'TCP' }, { title: 'UDP' }];
  const kinds = [{ title: 'Folder' }, { title: 'Volume' }];
  const restartMenu = current => new UIMenu({
    options: ['singleSelection'],
    children: restartPolicies.map(([value, title]) => new UIMenuAction({
      title, state: value === current ? 'on' : 'off', handler: () => { sheets.form.restart = value; },
    })),
  });
  const groups = [
    ['env', 'Environment', 'Variable', 'Add Variable'], ['ports', 'Ports', 'Port', 'Add Port'],
    ['mounts', 'Mounts', 'Mount', 'Add Mount'], ['labels', 'Labels', 'Label', 'Add Label'],
  ];
  const cancelled = event => { event.preventDefault(); dismissCreate(); };
</script>

{#snippet field(key, label, value, set, { placeholder = 'Optional', secure = false, testid = 'create-' + key } = {})}
  <li class="ui-list-row ui-list-row--value">
    <span class="ui-list-key">{label}</span>
    <ui-text-field text={value} {placeholder} accessibility-label={label} textColor={result.fields.has(key) ? red : null}
      isSecureTextEntry={secure} autocapitalization-type="none" autocorrection-type="no" spell-checking-type="no" data-testid={testid}
      disabled={sheets.creating} oneditingChanged={event => set(event.detail.text)}></ui-text-field>
  </li>
{/snippet}

{#snippet toggle(label, isOn, set, testid)}
  <li class="ui-list-row">
    <span class="ui-list-content">{label}</span>
    <ui-switch {isOn} aria-label={label} data-testid={testid} disabled={sheets.creating}
      onvalueChanged={event => set(event.detail.isOn)}></ui-switch>
  </li>
{/snippet}

{#snippet footer(group, hint)}
  {#if result.errors[group]}
    <p class="ui-section-footer ui-section-footer--error" data-testid={'create-error-' + group}>{result.errors[group]}</p>
  {:else if hint}
    <p class="ui-section-footer">{hint}</p>
  {/if}
{/snippet}

<dialog class="ui-sheet ui-sheet--form grouped-sheet create" id="create" aria-labelledby="create-title" data-testid="create-sheet"
  oncancel={cancelled} onclose={createClosed}>
  <form class="ui-sheet-form sheet-form" novalidate onsubmit={event => { event.preventDefault(); void create(); }}>
    <header class="ui-title-bar ui-title-bar--centered ui-sheet-header">
      <button class="ui-toolbar-back" type="button" disabled={sheets.creating} data-testid="create-cancel" onclick={dismissCreate}>Cancel</button>
      <h2 id="create-title" class="ui-title-bar-title">New Container</h2>
      <div class="ui-title-bar-actions">
        {#if sheets.creating}
          <ui-activity-indicator-view indicator-style="medium" data-testid="create-busy"></ui-activity-indicator-view>
        {:else}
          <button class="ui-toolbar-back" type="submit" disabled={!result.ready} data-testid="create-submit"><strong>Create</strong></button>
        {/if}
      </div>
    </header>
    {#if sheets.banner}<p class="ui-section-footer ui-section-footer--error" role="alert" data-testid="create-banner">{sheets.banner}</p>{/if}

    <section class="ui-section">
      <ul class="ui-list ui-list--inset-grouped">
        {@render field('image', 'Image', form.image, text => { sheets.form.image = text; }, { placeholder: 'Required, like nginx:1.29' })}
      </ul>
      {@render footer('image', 'The image to run. Docker pulls it when it isn’t here yet.')}
    </section>
    <section class="ui-section">
      <ul class="ui-list ui-list--inset-grouped">
        {@render field('name', 'Name', form.name, text => { sheets.form.name = text; })}
      </ul>
      {@render footer('name', 'Leave empty and Docker picks a name.')}
    </section>
    <section class="ui-section">
      <ul class="ui-list ui-list--inset-grouped">
        {@render field('command', 'Command', form.command, text => { sheets.form.command = text; })}
        {@render field('entrypoint', 'Entrypoint', form.entrypoint, text => { sheets.form.entrypoint = text; })}
      </ul>
      {@render footer('command', 'Leave both empty to use the image’s own.')}
    </section>

    {#each groups as [group, title, noun, add] (group)}
      <section class="ui-section" aria-labelledby={'create-' + group + '-title'}>
        <h3 id={'create-' + group + '-title'} class="ui-section-header">{title}</h3>
        <ul class="ui-list ui-list--inset-grouped" data-testid={'create-' + group}>
          {#each form[group] as row, index (index)}
            <li class="ui-list-row">
              <span class="ui-list-content ui-list-secondary">{noun} {index + 1}</span>
              <button class="ui-action-button ui-action-button--danger" type="button" aria-label={'Remove ' + noun.toLocaleLowerCase() + ' ' + (index + 1)}
                onclick={() => removeRow(group, index)}>Remove</button>
            </li>
            {#if group === 'env' || group === 'labels'}
              {@render field(`${group}.${index}.name`, 'Name', row.name, text => { row.name = text; }, { placeholder: '', testid: `create-${group}-${index}-name` })}
              {@render field(`${group}.${index}.value`, 'Value', row.value, text => { row.value = text; },
                { placeholder: '', secure: group === 'env' && !form.showValues, testid: `create-${group}-${index}-value` })}
            {:else if group === 'ports'}
              {@render field(`ports.${index}.address`, 'Host IP', row.address, text => { row.address = text; }, { placeholder: 'Any address', testid: `create-ports-${index}-address` })}
              {@render field(`ports.${index}.host`, 'Host Port', row.host, text => { row.host = text; }, { testid: `create-ports-${index}-host` })}
              {@render field(`ports.${index}.container`, 'Container', row.container, text => { row.container = text; }, { placeholder: 'Required', testid: `create-ports-${index}-container` })}
              <li class="ui-list-row">
                <span class="ui-list-content">Protocol</span>
                <ui-segmented-control items={protocols} selectedSegmentIndex={row.protocol === 'udp' ? 1 : 0} aria-label="Protocol"
                  onvalueChanged={event => { row.protocol = event.target.selectedSegmentIndex ? 'udp' : 'tcp'; }}></ui-segmented-control>
              </li>
            {:else}
              <li class="ui-list-row">
                <span class="ui-list-content">Kind</span>
                <ui-segmented-control items={kinds} selectedSegmentIndex={row.kind === 'volume' ? 1 : 0} aria-label="Kind"
                  onvalueChanged={event => { row.kind = event.target.selectedSegmentIndex ? 'volume' : 'folder'; }}></ui-segmented-control>
              </li>
              {@render field(`mounts.${index}.source`, row.kind === 'folder' ? 'Folder' : 'Volume', row.source, text => { row.source = text; },
                { placeholder: row.kind === 'folder' ? '/srv/data' : 'data', testid: `create-mounts-${index}-source` })}
              {@render field(`mounts.${index}.target`, 'Target', row.target, text => { row.target = text; }, { placeholder: '/data', testid: `create-mounts-${index}-target` })}
              {@render toggle('Read-Only', row.readOnly, on => { row.readOnly = on; }, `create-mounts-${index}-readonly`)}
            {/if}
          {/each}
          {#if group === 'env' && form.env.length}
            {@render toggle('Show Values', form.showValues, on => { sheets.form.showValues = on; }, 'create-show-values')}
          {/if}
          {#if group === 'ports'}
            {@render toggle('Publish Every Exposed Port', form.publishAll, on => { sheets.form.publishAll = on; }, 'create-publish-all')}
          {/if}
          <li class="ui-list-row">
            <button class="ui-toolbar-back" type="button" data-testid={'create-add-' + group} onclick={() => addRow(group)}>
              <ui-image-view image="plus.circle.fill" point-size="17" aria-hidden="true"></ui-image-view><span>{add}</span>
            </button>
          </li>
        </ul>
        {@render footer(group)}
      </section>
    {/each}

    <section class="ui-section" aria-labelledby="create-run-title">
      <h3 id="create-run-title" class="ui-section-header">Running</h3>
      <ul class="ui-list ui-list--inset-grouped">
        {@render field('network', 'Network', form.network, text => { sheets.form.network = text; }, { placeholder: 'Required' })}
        <li class="ui-list-row">
          <span class="ui-list-content">Restart Policy</span>
          <ui-button configuration="plain" title={new Map(restartPolicies).get(form.restart)} image="chevron.up.chevron.down"
            image-placement="trailing" symbol-point-size="12" shows-menu-as-primary-action menu={restartMenu(form.restart)}
            data-testid="create-restart"></ui-button>
        </li>
        {#if form.restart === 'on-failure'}
          {@render field('retries', 'Retries', form.retries, text => { sheets.form.retries = text; }, { placeholder: 'No limit' })}
        {/if}
        {@render toggle('Start Now', form.startNow, on => { sheets.form.startNow = on; }, 'create-start-now')}
      </ul>
      {@render footer('run', form.startNow ? '' : 'The container is created and not started.')}
    </section>
    <section class="ui-section" aria-labelledby="create-other-title">
      <h3 id="create-other-title" class="ui-section-header">Other</h3>
      <ul class="ui-list ui-list--inset-grouped">
        {@render field('workdir', 'Working Folder', form.workdir, text => { sheets.form.workdir = text; })}
        {@render field('user', 'User', form.user, text => { sheets.form.user = text; })}
        {@render field('hostname', 'Host Name', form.hostname, text => { sheets.form.hostname = text; })}
      </ul>
      {@render footer('other')}
    </section>
  </form>
</dialog>
