import { SEVERITY_LABEL } from '../config.js';
import { h } from '../utils/dom.js';

export const severityBadge = (severity) => h('span', { class: `badge sev-${severity}`, text: SEVERITY_LABEL[severity] || severity });

export const statusPill = (status) => h('span', { class: `pill status-${status}` }, h('i', { class: 'dot' }), status);

export const decisionPill = (decision) => h('span', { class: `pill decision-${decision}`, text: decision });

export function miniSeverityBars(counts) {
  return h('span', { class: 'mini-sev', 'aria-label': 'Findings by severity' },
    ['critical', 'high', 'medium', 'low', 'info'].filter((k) => counts[k]).map((k) =>
      h('span', { class: `mini sev-${k}`, title: `${k}: ${counts[k]}`, text: counts[k] })));
}
