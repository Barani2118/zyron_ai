import { api } from './api-client.js';

export const authApi = {
  me: () => api('/auth/me'),
  login: (username, password) => api('/auth/login', { method: 'POST', body: { username, password } }),
  register: (username, password) => api('/auth/register', { method: 'POST', body: { username, password } }),
  logout: () => api('/auth/logout', { method: 'POST' }),
};
