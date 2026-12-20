import { h, mount } from './utils/dom.js';
import { buildShell } from './components/nav.js';
import { getState } from './state.js';

// path pattern, section for the sidebar highlight, page title, module loader, is the page public?
const ROUTES = [
  [/^\/login$/, null, 'Sign in', () => import('./modules/auth/index.js'), true],
  [/^\/dashboard$/, 'dashboard', 'Dashboard', () => import('./modules/dashboard/index.js')],
  [/^\/scan-center$/, 'scan-center', 'Scan center', () => import('./modules/scan-center/index.js')],
  [/^\/history$/, 'history', 'History', () => import('./modules/history/index.js')],
  [/^\/notifications$/, 'notifications', 'Notifications', () => import('./modules/notifications/index.js')],
  [/^\/settings$/, 'settings', 'Settings', () => import('./modules/settings/index.js')],
  [/^\/scan\/(\d+)\/progress$/, 'scan-center', 'Scan progress', () => import('./modules/scan-progress/index.js')],
  [/^\/scan\/(\d+)\/findings$/, 'history', 'Findings', () => import('./modules/findings/index.js')],
  [/^\/scan\/(\d+)\/ai$/, 'history', 'AI analysis', () => import('./modules/ai-analysis/index.js')],
  [/^\/scan\/(\d+)\/review$/, 'history', 'Fix review', () => import('./modules/fix-review/index.js')],
  [/^\/scan\/(\d+)\/testing$/, 'history', 'Testing', () => import('./modules/testing/index.js')],
  [/^\/scan\/(\d+)\/rescan$/, 'history', 'Re-scan', () => import('./modules/rescanning/index.js')],
  [/^\/scan\/(\d+)\/report$/, 'history', 'Report', () => import('./modules/reports/index.js')],
];

export function navigate(path) {
  if (location.hash === `#${path}`) window.dispatchEvent(new HashChangeEvent('hashchange'));
  else location.hash = path;
}

export function startRouter(root) {
  let shell = null;
  let cleanups = [];
  let token = 0;

  async function render() {
    const mine = ++token;
    cleanups.forEach((fn) => { try { fn(); } catch { /* ignore */ } });
    cleanups = [];
    const path = location.hash.slice(1) || '/dashboard';
    const match = ROUTES.map((route) => [route, route[0].exec(path)]).find(([, m]) => m);
    const loggedIn = Boolean(getState().user);

    if (!match) return navigate(loggedIn ? '/dashboard' : '/login');
    const [[, section, title, load, isPublic], found] = match;
    if (!isPublic && !loggedIn) return navigate('/login');
    if (isPublic && loggedIn) return navigate('/dashboard');

    let container = root;
    if (isPublic) {
      shell?.destroy();
      shell = null;
      document.body.classList.remove('nav-open');
    } else {
      if (!shell) shell = buildShell(root, navigate);
      shell.setActive(section, title);
      container = shell.view;
    }
    document.title = `${title} · Zyron-AI`;
    mount(container, h('div', { class: 'page-loading' }, h('div', { class: 'spinner' })));

    try {
      const module = await load();
      if (mine !== token) return;
      mount(container);
      const ctx = {
        root: container, params: found.slice(1), navigate,
        onCleanup: (fn) => cleanups.push(fn),
        isCurrent: () => mine === token,
      };
      await module.render(ctx);
      container.classList.remove('page-enter');
      void container.offsetWidth;
      container.classList.add('page-enter');
      if (!isPublic) container.focus({ preventScroll: true });
    } catch (error) {
      if (mine !== token) return;
      mount(container, h('div', { class: 'card empty' }, h('h2', { text: 'Something went wrong' }), h('p', { class: 'muted', text: error.message || 'Unknown error' })));
    }
  }

  window.addEventListener('hashchange', render);
  window.addEventListener('zyron:unauthorized', () => { shell = null; navigate('/login'); });
  render();
}
