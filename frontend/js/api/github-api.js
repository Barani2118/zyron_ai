import { repoLooksValid } from '../utils/format.js';
import { scanApi } from './scan-api.js';

export const githubApi = {
  looksValid: repoLooksValid,
  scanRepo: (address) => scanApi.create('repo', address),
};
