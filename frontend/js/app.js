import { authApi } from './api/auth-api.js';
import { metaApi } from './api/meta-api.js';
import { initTilt } from './components/tilt.js';
import { startRouter } from './router.js';
import { getState, setState } from './state.js';

async function boot() {
  const root = document.getElementById('app');
  initTilt();
  try {
    const data = await authApi.me();
    setState({ user: data.user, unread: data.unread || 0, csrf: data.csrf });
  } catch {
    setState({ user: null });
  }
  startRouter(root);
  setInterval(async () => {                                   // keeps the bell badge fresh
    if (!getState().user || document.hidden) return;
    try { setState({ unread: (await metaApi.notifications()).unread }); } catch { /* offline */ }
  }, 15000);
}

boot();
