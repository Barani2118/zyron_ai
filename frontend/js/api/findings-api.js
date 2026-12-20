import { api } from './api-client.js';

export const findingsApi = {
  list: (scanId, filters = {}) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString();
    return api(`/scans/${scanId}/findings${query ? `?${query}` : ''}`);
  },
};
