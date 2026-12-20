import { api } from './api-client.js';

export const reportsApi = {
  get: (scanId) => api(`/scans/${scanId}/report`),
  markdownUrl: (scanId) => `/api/scans/${scanId}/report.md`,
};
