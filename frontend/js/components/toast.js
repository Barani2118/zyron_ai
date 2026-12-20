import { h, icon } from '../utils/dom.js';

let host;

export function toast(message, type = 'info') {
  if (!host) { host = h('div', { class: 'toasts', role: 'status', 'aria-live': 'polite' }); document.body.append(host); }
  const item = h('div', { class: `toast ${type}` }, icon(type === 'error' ? 'alert' : type === 'success' ? 'check' : 'bolt', 18), h('span', { text: message }));
  host.append(item);
  setTimeout(() => { item.classList.add('leaving'); setTimeout(() => item.remove(), 350); }, type === 'error' ? 6000 : 3500);
}
