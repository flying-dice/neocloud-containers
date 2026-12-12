import 'uikit-lit/styles/fleet-base';
import 'uikit-lit/styles/fleet-list';
import 'uikit-lit/styles/fleet-toolbar';
import 'uikit-lit/styles/fleet-workspace';
import 'uikit-lit/styles/fleet-dialog';
import '../node_modules/uikit-lit/dist/foundation/system-fonts.js';
import '../node_modules/uikit-lit/dist/components/templates/window.js';
import '../node_modules/uikit-lit/dist/components/atoms/button.js';
import '../node_modules/uikit-lit/dist/components/atoms/image-view.js';
import '../node_modules/uikit-lit/dist/components/atoms/switch.js';
import '../node_modules/uikit-lit/dist/components/atoms/segmented-control.js';
import '../node_modules/uikit-lit/dist/components/atoms/search-text-field.js';
import '../node_modules/uikit-lit/dist/components/atoms/activity-indicator-view.js';
import '../node_modules/uikit-lit/dist/components/molecules/content-unavailable-view.js';
import '../node_modules/uikit-lit/dist/components/organisms/menu.js';
import { UIImage } from '../node_modules/uikit-lit/dist/foundation/image.js';

// SF Symbols the approved card uses that the kit's open set does not bundle.
const files = import.meta.glob('../node_modules/@phosphor-icons/core/assets/{regular/{cube,hard-drive,graph,desktop,stop,circle-dashed},fill/{cube-fill,play-circle-fill,pause-circle-fill,stop-circle-fill,arrow-clockwise-fill,question-fill}}.svg', {
  eager: true, query: '?raw', import: 'default',
});
const icons = {
  'cube': 'regular/cube',
  'cube.fill': 'fill/cube-fill',
  'externaldrive': 'regular/hard-drive',
  'point.3.connected.trianglepath.dotted': 'regular/graph',
  'desktopcomputer': 'regular/desktop',
  'stop': 'regular/stop',
  'circle.dashed': 'regular/circle-dashed',
  'play.circle.fill': 'fill/play-circle-fill',
  'pause.circle.fill': 'fill/pause-circle-fill',
  'stop.circle.fill': 'fill/stop-circle-fill',
  'arrow.clockwise.circle.fill': 'fill/arrow-clockwise-fill',
  'questionmark.circle.fill': 'fill/question-fill',
};
UIImage.registerBundledSvgSymbols(Object.fromEntries(
  Object.entries(icons).map(([name, file]) => [name, files['../node_modules/@phosphor-icons/core/assets/' + file + '.svg']]),
));
