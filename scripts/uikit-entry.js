import 'uikit-lit/styles/fleet-toolbar';
import 'uikit-lit/styles/fleet-workspace';
import 'uikit-lit/styles/fleet-list';
import 'uikit-lit/styles/fleet-dialog';
import '../node_modules/uikit-lit/dist/foundation/system-fonts.js';
import '../node_modules/uikit-lit/dist/components/templates/window.js';
import '../node_modules/uikit-lit/dist/components/atoms/button.js';
import { UIImage } from '../node_modules/uikit-lit/dist/foundation/image.js';
export { observeWorkspaceBreakpointFocus } from 'uikit-lit/foundation';

const files = import.meta.glob('../node_modules/@phosphor-icons/core/assets/regular/{archive,caret-left,caret-right,cube,file-text,hard-drives,magnifying-glass,network,sidebar}.svg', {
  eager: true, query: '?raw', import: 'default',
});
UIImage.registerBundledSvgSymbols(files);
