import { api } from './api-client.js';

export const metaApi = {
  dashboard: () => api('/dashboard'),
  settings: () => api('/settings'),
  notifications: () => api('/notifications'),
  markNotificationsRead: () => api('/notifications/read', { method: 'POST' }),
};
