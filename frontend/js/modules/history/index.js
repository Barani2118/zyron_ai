import { historyApi } from '../../api/history-api.js';
import { miniSeverityBars, statusPill } from '../../components/badges.js';
import { emptyState, pageHeader, stagger } from '../../components/page.js';
import { KIND_LABEL } from '../../config.js';
import { h, mount } from '../../utils/dom.js';
import { formatDate } from '../../utils/format.js';

export async function render({ root, onCleanup }) {
  const filters = { status: '', kind: '', q: '' };
  const holder = h('div');
  let timer = 0;
  onCleanup(() => clearTimeout(timer));

  async function load() {
    const { scans } = await historyApi.list(filters);
    mount(holder, scans.length
      ? h('div', { class: 'table-wrap card' }, h('table', { class: 'table' },
        h('thead', {}, h('tr', {}, ['#', 'Target', 'Type', 'Started', 'Status', 'Findings', ''].map((t) => h('th', { text: t })))),
        h('tbody', {}, scans.map((scan) => h('tr', {},
          h('td', { text: scan.id }), h('td', { class: 'wrap' }, h('strong', { text: scan.label }), scan.parent_scan_id ? h('span', { class: 'muted', text: ` re-scan of #${scan.parent_scan_id}` }) : null),
          h('td', { text: KIND_LABEL[scan.kind] || scan.kind }), h('td', { text: formatDate(scan.created_at) }), h('td', {}, statusPill(scan.status)),
          h('td', {}, scan.status === 'done' ? miniSeverityBars(scan.severity) : null, scan.status === 'done' && !scan.total ? h('span', { class: 'muted', text: 'none' }) : null),
          h('td', {}, h('a', { class: 'btn btn-ghost btn-sm', href: scan.status === 'done' ? `#/scan/${scan.id}/findings` : `#/scan/${scan.id}/progress`, text: 'Open' })))))))
      : emptyState('No scans found', 'Try other filters, or start a new scan.', h('a', { class: 'btn btn-gold btn-sm', href: '#/scan-center', text: 'Start a scan' })));
  }
  const select = (key, options) => h('select', { 'aria-label': key, onchange: (e) => { filters[key] = e.target.value; load(); } },
    options.map(([value, label]) => h('option', { value, text: label })));
  mount(root, pageHeader('History', 'Every scan you have run'), ...stagger([
    h('div', { class: 'toolbar card' }, h('div', { class: 'toolbar-row' },
      h('input', { type: 'search', placeholder: 'Search by target…', 'aria-label': 'Search', oninput: (e) => { clearTimeout(timer); timer = setTimeout(() => { filters.q = e.target.value.trim(); load(); }, 250); } }),
      select('status', [['', 'Any status'], ['done', 'Finished'], ['running', 'Running'], ['failed', 'Failed']]),
      select('kind', [['', 'Any type'], ['website', 'Website'], ['repo', 'GitHub repo'], ['upload', 'ZIP upload'], ['folder', 'Local folder']]))), holder]));
  await load();
}
