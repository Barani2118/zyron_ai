import { api } from './api-client.js';

export const fixApi = {
  decide: (findingId, decision) => api(`/findings/${findingId}/decision`, { method: 'POST', body: { decision } }),
  exportUrl: (scanId) => `/api/scans/${scanId}/export`,
  testStatus: (scanId) => api(`/scans/${scanId}/tests`),
  runTests: (scanId) => api(`/scans/${scanId}/tests`, { method: 'POST' }),
};
