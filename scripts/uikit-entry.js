import 'uikit-lit/styles/fleet-toolbar';
import 'uikit-lit/styles/fleet-workspace';
import 'uikit-lit/styles/fleet-list';
import 'uikit-lit/styles/fleet-dialog';
import '../node_modules/uikit-lit/dist/foundation/system-fonts.js';
import '../node_modules/uikit-lit/dist/components/templates/window.js';
import '../node_modules/uikit-lit/dist/components/atoms/button.js';
import { UIImage } from '../node_modules/uikit-lit/dist/foundation/image.js';

const files = import.meta.glob('../node_modules/@phosphor-icons/core/assets/regular/{archive,caret-left,caret-right,cube,file-text,hard-drives,magnifying-glass,network,sidebar}.svg', {
  eager: true, query: '?raw', import: 'default',
});
const symbols = Object.entries(files).map(([file, source]) => {
  const name = file.split('/').at(-1).replace('.svg', '');
  const svg = new DOMParser().parseFromString(source, 'image/svg+xml').documentElement;
  return [name, { viewBox: svg.getAttribute('viewBox'), svg: '<g fill="currentColor">' + svg.innerHTML + '</g>' }];
});
UIImage.registerSymbols(Object.fromEntries(symbols));
