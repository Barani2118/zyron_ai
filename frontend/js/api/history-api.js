import { api } from './api-client.js';

export const historyApi = {
  list: (filters = {}) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString();
    return api(`/history${query ? `?${query}` : ''}`);
  },
};
