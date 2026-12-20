import { findingsApi } from '../../api/findings-api.js';
import { historyApi } from '../../api/history-api.js';
import { scanApi } from '../../api/scan-api.js';
import { severityBadge } from '../../components/badges.js';
import { guard, scanHeader, stagger } from '../../components/page.js';
import { scanTabs } from '../../components/scan-tabs.js';
import { h, icon, mount } from '../../utils/dom.js';
import { formatDate } from '../../utils/format.js';

function comparison(c) {
  const bar = (label, value, max, tone) => h('div', { class: 'cmp-row' }, h('span', { text: label }),
    h('div', { class: 'cmp-bar' }, (() => { const fill = h('i', { class: tone }); requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.width = `${max ? (value / max) * 100 : 0}%`; })); return fill; })()),
    h('b', { text: value }));
  const max = Math.max(c.before, c.after, 1);
  return h('section', { class: 'card' }, h('h2', {}, 'Before and after ', h('a', { class: 'muted', href: `#/scan/${c.parent_id}/findings`, text: `(vs scan #${c.parent_id})` })),
    bar('Findings before', c.before, max, 'before'), bar('Findings now', c.after, max, 'after'),
    h('div', { class: 'cmp-stats' }, h('div', {}, h('strong', { text: c.passed }), h('span', { class: 'muted', text: 'fixes passed' })),
      h('div', {}, h('strong', { text: c.failed }), h('span', { class: 'muted', text: 'fixes failed' })),
      h('div', {}, h('strong', { text: c.new_issues }), h('span', { class: 'muted', text: 'new issues' }))));
}

export async function render({ root, params, navigate }) {
  const id = params[0];
  const [{ scan }, { findings }, { scans }] = await Promise.all([scanApi.get(id), findingsApi.list(id, { decision: 'approved' }), historyApi.list()]);
  const children = scans.filter((s) => s.parent_scan_id === Number(id));
  const file = scan.kind === 'upload' ? h('input', { type: 'file', accept: '.zip,application/zip', 'aria-label': 'Fixed project ZIP' }) : null;
  const go = h('button', { class: 'btn btn-gold', type: 'button', disabled: scan.status === 'done' ? null : true, onclick: async (event) => {
    if (file && !file.files[0]) { file.focus(); return; }
    const data = await guard(() => scanApi.rescan(id, file?.files[0]), event.currentTarget);
    if (data) navigate(`/scan/${data.scan_id}/progress`);
  } }, icon('refresh', 18), 'Re-scan now');

  mount(root, ...stagger([scanHeader(scan), scanTabs(id, 'rescan'),
    scan.comparison ? comparison(scan.comparison) : null,
    h('section', { class: 'card' }, h('h2', { text: 'Prove that the fixes worked' }),
      h('ol', { class: 'steps' }, [
        'Apply the approved fixes in your own code.',
        scan.kind === 'website' ? 'Restart your website so the change is live.' : scan.kind === 'upload' ? 'Pack the fixed project as a new ZIP.' : 'Push or save the change.',
        'Press Re-scan. Every approved fix is marked passed or failed.'].map((t) => h('li', { text: t }))),
      file, go,
      scan.status === 'done' ? null : h('p', { class: 'hint', text: 'Only a finished scan can be re-scanned.' })),
    h('section', { class: 'card' }, h('h2', { text: 'Approved fixes' }),
      findings.length ? h('ul', { class: 'fixlist' }, findings.map((f) => h('li', {}, severityBadge(f.severity), h('span', { text: f.title }),
        h('span', { class: `pill retest-${f.retest_result}`, text: f.retest_result === 'not run' ? 'not re-tested' : `re-test ${f.retest_result}` }))))
        : h('p', { class: 'muted', text: 'No approved fixes yet. Approve some in Fix review first.' })),
    children.length ? h('section', { class: 'card' }, h('h2', { text: 'Earlier re-scans of this scan' }),
      h('ul', { class: 'fixlist' }, children.map((c) => h('li', {}, h('a', { href: `#/scan/${c.id}/findings`, text: `Scan #${c.id}` }), h('span', { class: 'muted', text: formatDate(c.created_at) }), h('span', { text: `${c.total} findings` }))))) : null]));
}
