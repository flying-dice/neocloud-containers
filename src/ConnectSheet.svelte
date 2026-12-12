<script>
  import { addressProblem, connect, createClosed, sheets } from './docker-sheets.svelte.js';

  let problem = $derived(addressProblem());
  const close = () => document.getElementById('connect').close();
</script>

<dialog class="ui-sheet ui-sheet--form grouped-sheet" id="connect" aria-labelledby="connect-title" data-testid="connect-sheet" onclose={createClosed}>
  <form class="ui-sheet-form sheet-form" novalidate onsubmit={event => { event.preventDefault(); void connect(); }}>
    <header class="ui-title-bar ui-title-bar--centered ui-sheet-header">
      <button class="ui-toolbar-back" type="button" disabled={sheets.connecting} data-testid="connect-cancel" onclick={close}>Cancel</button>
      <h2 id="connect-title" class="ui-title-bar-title">Choose Docker</h2>
      <div class="ui-title-bar-actions">
        <button class="ui-toolbar-back" type="submit" disabled={!!problem || sheets.connecting} data-testid="connect-submit"><strong>Connect</strong></button>
      </div>
    </header>
    {#if sheets.connectError}<p class="ui-section-footer ui-section-footer--error" role="alert" data-testid="connect-banner">{sheets.connectError}</p>{/if}
    <section class="ui-section">
      <ul class="ui-list ui-list--inset-grouped">
        <li class="ui-list-row ui-list-row--value">
          <span class="ui-list-key">Address</span>
          <ui-text-field text={sheets.address} placeholder="This Node" accessibility-label="Docker address"
            textColor={problem ? 'var(--fleet-red)' : null} autocapitalization-type="none" autocorrection-type="no" spell-checking-type="no"
            return-key-type="go" data-testid="docker-address" oneditingChanged={event => { sheets.address = event.detail.text; }}
            onprimaryActionTriggered={() => connect()}></ui-text-field>
        </li>
      </ul>
      {#if problem}
        <p class="ui-section-footer ui-section-footer--error" data-testid="docker-address-error">{problem}</p>
      {:else}
        <p class="ui-section-footer">A unix://, tcp:// or ssh:// address. Leave it empty for the Docker on this node.</p>
      {/if}
    </section>
  </form>
</dialog>
