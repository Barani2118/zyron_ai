import { API_BASE } from '../config.js';
import { getState, setState } from '../state.js';

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

async function ensureCsrf() {
  if (!getState().csrf) {
    const response = await fetch(`${API_BASE}/auth/csrf`, { credentials: 'same-origin' });
    setState({ csrf: (await response.json()).csrf });
  }
  return getState().csrf;
}

export async function api(path, { method = 'GET', body, form } = {}) {
  const headers = {};
  const options = { method, credentials: 'same-origin', headers };
  if (method !== 'GET') {
    headers['X-CSRF-Token'] = await ensureCsrf();
    if (form) options.body = form;
    else { headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body || {}); }
  }
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, options);
  } catch {
    throw new ApiError('Cannot reach the Zyron-AI server. Is it running?', 0);
  }
  let data = {};
  try { data = await response.json(); } catch { /* not JSON */ }
  if (data.csrf) setState({ csrf: data.csrf });
  if (response.status === 401 && path !== '/auth/me') window.dispatchEvent(new CustomEvent('zyron:unauthorized'));
  if (!response.ok || data.ok === false) throw new ApiError(data.error || `Request failed (${response.status})`, response.status);
  return data;
}
