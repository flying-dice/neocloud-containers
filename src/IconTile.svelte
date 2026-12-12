<script>
  /** A pale tile in the tint (or a tone) with a glyph. */
  let { tone = undefined, symbol, size = 17 } = $props();
</script>

<span class="ui-list-icon-tile ui-list-icon-tile--tinted" data-tone={tone} aria-hidden="true">
  <ui-image-view image={symbol} point-size={size} tint-color="currentColor"></ui-image-view>
</span>
