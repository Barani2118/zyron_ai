import { api } from './api-client.js';

export const scanApi = {
  create: (kind, target) => api('/scans', { method: 'POST', body: { kind, target } }),
  upload: (file) => { const form = new FormData(); form.append('file', file); return api('/scans/upload', { method: 'POST', form }); },
  get: (id) => api(`/scans/${id}`),
  rescan: (id, file) => {
    if (!file) return api(`/scans/${id}/rescan`, { method: 'POST' });
    const form = new FormData(); form.append('file', file);
    return api(`/scans/${id}/rescan`, { method: 'POST', form });
  },
};
