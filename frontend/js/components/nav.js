import { authApi } from '../api/auth-api.js';
import { getState, setState, subscribe } from '../state.js';
import { h, icon, mount } from '../utils/dom.js';

const ITEMS = [
  ['dashboard', 'Dashboard', 'dashboard'],
  ['scan-center', 'Scan center', 'scan'],
  ['history', 'History', 'history'],
  ['notifications', 'Notifications', 'bell'],
  ['settings', 'Settings', 'settings'],
];

export function buildShell(root, navigate) {
  const view = h('main', { id: 'view', class: 'view', tabindex: '-1' });
  const badge = h('span', { class: 'nav-badge', hidden: true });
  const links = ITEMS.map(([key, label, glyph]) => h('a', { href: `#/${key}`, 'data-key': key, class: 'nav-link' },
    icon(glyph, 20), h('span', { text: label }), key === 'notifications' ? badge : null));
  const sidebar = h('aside', { class: 'sidebar', id: 'sidebar' },
    h('a', { class: 'brand', href: '#/dashboard' }, h('img', { src: '/assets/icons/logo.svg', alt: '', width: 34, height: 34 }),
      h('span', { class: 'brand-name' }, 'Zyron', h('b', { text: '-AI' }))),
    h('nav', { class: 'nav', 'aria-label': 'Main' }, links),
    h('div', { class: 'sidebar-foot' },
      h('div', { class: 'who' }, h('span', { class: 'avatar', text: (getState().user?.username || '?')[0].toUpperCase() }),
        h('span', { class: 'who-name', text: getState().user?.username || '' })),
      h('button', { class: 'btn btn-ghost btn-sm', type: 'button', onclick: async () => {
        try { await authApi.logout(); } catch { /* ignore */ }
        setState({ user: null, unread: 0 });
        navigate('/login');
      } }, icon('logout', 16), 'Log out')));
  const title = h('span', { class: 'topbar-title', id: 'topbar-title', text: 'Zyron-AI' });
  const topbar = h('header', { class: 'topbar' },
    h('button', { class: 'icon-btn menu-toggle', type: 'button', 'aria-label': 'Open menu', onclick: () => document.body.classList.toggle('nav-open') }, icon('menu')),
    title,
    h('a', { class: 'icon-btn bell', href: '#/notifications', 'aria-label': 'Notifications' }, icon('bell')),
    h('a', { class: 'btn btn-gold btn-sm', href: '#/scan-center' }, icon('scan', 16), 'New scan'));
  mount(root, h('div', { class: 'shell' }, sidebar, h('div', { class: 'main' }, topbar, view),
    h('div', { class: 'scrim', onclick: () => document.body.classList.remove('nav-open') })));

  const unsubscribe = subscribe((state) => {
    badge.hidden = !state.unread;
    badge.textContent = state.unread > 9 ? '9+' : String(state.unread);
  });
  badge.hidden = !getState().unread;
  badge.textContent = String(getState().unread);

  return {
    view,
    setActive(key, label) {
      links.forEach((a) => a.classList.toggle('active', a.dataset.key === key));
      title.textContent = label;
      document.body.classList.remove('nav-open');
    },
    destroy: unsubscribe,
  };
}
