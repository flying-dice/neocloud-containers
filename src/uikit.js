import 'uikit-lit/styles/fleet-base';
import 'uikit-lit/styles/fleet-list';
import 'uikit-lit/styles/fleet-toolbar';
import 'uikit-lit/styles/fleet-workspace';
import 'uikit-lit/styles/fleet-dialog';
import '../node_modules/uikit-lit/dist/foundation/system-fonts.js';
import '../node_modules/uikit-lit/dist/components/templates/window.js';
import '../node_modules/uikit-lit/dist/components/atoms/button.js';
import '../node_modules/uikit-lit/dist/components/atoms/image-view.js';
import '../node_modules/uikit-lit/dist/components/atoms/icon-tile.js';
import '../node_modules/uikit-lit/dist/components/atoms/switch.js';
import '../node_modules/uikit-lit/dist/components/atoms/segmented-control.js';
import '../node_modules/uikit-lit/dist/components/atoms/search-text-field.js';
import '../node_modules/uikit-lit/dist/components/atoms/activity-indicator-view.js';
import '../node_modules/uikit-lit/dist/components/molecules/content-unavailable-view.js';
import '../node_modules/uikit-lit/dist/components/organisms/menu.js';
import { registerFleetSymbols } from 'uikit-lit/foundation';
import { UIImage } from '../node_modules/uikit-lit/dist/foundation/image.js';

// SF Symbols the approved card uses that neither the kit's open set nor its shared Fleet fallbacks bundle.
const files = import.meta.glob('../node_modules/@phosphor-icons/core/assets/{regular/stop,fill/{cube-fill,circle-notch-fill}}.svg', {
  eager: true, query: '?raw', import: 'default',
});
const icons = {
  'cube.fill': 'fill/cube-fill',
  'stop': 'regular/stop',
  // The card's Restarting disc: Phosphor has no clockwise arrow on a filled disc, so the state draws its filled circle
  // with a near-closed ring cut out, the nearest of the filled discs its siblings use (play, pause, stop).
  'arrow.clockwise.circle.fill': 'fill/circle-notch-fill',
};
UIImage.registerBundledSvgSymbols(Object.fromEntries(
  Object.entries(icons).map(([name, file]) => [name, files['../node_modules/@phosphor-icons/core/assets/' + file + '.svg']]),
));
// The cube, drive, network, desktop, dashed circle and state circles the cards share.
registerFleetSymbols();
