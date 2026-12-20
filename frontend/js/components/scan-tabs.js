import { h, icon } from '../utils/dom.js';

const TABS = [
  ['findings', 'Findings', 'list'],
  ['ai', 'AI analysis', 'sparkles'],
  ['review', 'Fix review', 'check'],
  ['testing', 'Testing', 'flask'],
  ['rescan', 'Re-scan', 'refresh'],
  ['report', 'Report', 'clipboard'],
];

export function scanTabs(scanId, active) {
  return h('nav', { class: 'scan-tabs', 'aria-label': 'Scan sections' },
    TABS.map(([key, label, glyph]) => h('a', { href: `#/scan/${scanId}/${key}`, class: key === active ? 'active' : '', 'aria-current': key === active ? 'page' : null },
      icon(glyph, 16), label)));
}
