// A very small shared store: who is logged in, the CSRF token, the unread notification count.
const listeners = new Set();
const state = { user: null, csrf: null, unread: 0, settings: null };

export function getState() { return state; }

export function setState(patch) {
  Object.assign(state, patch);
  listeners.forEach((fn) => fn(state));
}

export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}
