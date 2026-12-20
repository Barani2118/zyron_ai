import { api } from './api-client.js';

export const aiApi = {
  explain: (findingId) => api(`/findings/${findingId}/explain`, { method: 'POST' }),
  explainAll: (scanId) => api(`/scans/${scanId}/explain-all`, { method: 'POST' }),
};
