<script>
  import { onMount } from 'svelte';
  import { app, setPrimaryOpen, showsContainers, start } from './containers.svelte.js';
  import Sidebar from './Sidebar.svelte';
  import Inventory from './Inventory.svelte';
  import ContainerDetail from './ContainerDetail.svelte';
  import RecipeSheets from './RecipeSheets.svelte';
  import CreateSheet from './CreateSheet.svelte';
  import ConnectSheet from './ConnectSheet.svelte';

  onMount(start);
</script>

<ui-window draws-system-chrome="false" tint-color="light-dark(#2659c7, #93b8ff)">
  <main id="workspace" class="ui-workspace" class:ui-workspace--no-detail={!showsContainers()} class:show-primary={app.primaryOpen}
    class:show-detail={app.showDetail} data-testid="workspace" data-section={app.section}>
    <Sidebar />
    <Inventory />
    <ContainerDetail />
    <div class="ui-workspace-scrim" aria-hidden="true" data-testid="sidebar-scrim" onclick={() => setPrimaryOpen(false)}></div>
  </main>
  <CreateSheet />
  <ConnectSheet />
  <RecipeSheets />
</ui-window>
