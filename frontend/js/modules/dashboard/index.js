import { metaApi } from '../../api/meta-api.js';
import { miniSeverityBars, statusPill } from '../../components/badges.js';
import { donut, sparkline } from '../../components/charts.js';
import { emptyState, pageHeader, stagger } from '../../components/page.js';
import { createScene } from '../../components/scene3d.js';
import { getState } from '../../state.js';
import { h, icon, mount } from '../../utils/dom.js';
import { countUp, formatDate } from '../../utils/format.js';

function stat(label, value, glyph, tone = '') {
  const number = h('strong', { text: '0' });
  countUp(number, value);
  return h('div', { class: `card stat tilt ${tone}` }, h('span', { class: 'stat-icon' }, icon(glyph, 22)), number, h('span', { class: 'muted', text: label }));
}

export async function render({ root, onCleanup }) {
  const { dashboard: d } = await metaApi.dashboard();
  const canvas = h('canvas', { class: 'banner-canvas', 'aria-hidden': 'true' });
  const banner = h('section', { class: 'card banner' }, canvas,
    h('div', { class: 'banner-copy' },
      h('span', { class: 'eyebrow' }, icon('bolt', 16), 'Security overview'),
      h('h1', { class: 'serif' }, `Hello, ${getState().user?.username || 'there'}`),
      h('p', { class: 'muted', text: d.scans_total ? `${d.findings_open} open finding${d.findings_open === 1 ? '' : 's'} across your latest scans.` : 'Start your first scan to see your security picture here.' }),
      h('a', { class: 'btn btn-gold', href: '#/scan-center' }, icon('scan', 18), 'Start a scan')));

  const stats = h('div', { class: 'stats' },
    stat('Scans run', d.scans_total, 'history'),
    stat('Open findings', d.findings_open, 'alert', 'warn'),
    stat('Waiting for review', d.decisions.pending, 'clipboard'),
    stat('Fixes approved', d.decisions.approved, 'check', 'good'));

  const recent = d.recent.length
    ? h('ul', { class: 'recent' }, d.recent.map((scan) => h('li', {},
      h('a', { href: scan.status === 'done' ? `#/scan/${scan.id}/findings` : `#/scan/${scan.id}/progress` },
        h('span', { class: 'recent-main' }, h('strong', { text: scan.label }), h('span', { class: 'muted', text: `#${scan.id} · ${formatDate(scan.created_at)}` })),
        statusPill(scan.status), miniSeverityBars(scan.severity)))))
    : emptyState('No scans yet', 'Your scans will appear here.', h('a', { class: 'btn btn-gold btn-sm', href: '#/scan-center' }, 'Start a scan'));

  mount(root, pageHeader('Dashboard', 'Your security picture at a glance'), ...stagger([
    banner, stats,
    h('div', { class: 'grid-2' },
      h('section', { class: 'card' }, h('h2', { text: 'Open findings by severity' }), donut(d.severity)),
      h('section', { class: 'card' }, h('h2', { text: 'Findings per scan' }), sparkline(d.trend),
        h('p', { class: 'hint', text: 'Latest finished scans, oldest on the left.' }))),
    h('section', { class: 'card' }, h('h2', { text: 'Recent scans' }), recent)]));

  const scene = createScene(canvas, { scale: 0.34, offsetX: 0.28, speed: 0.8 });
  onCleanup(() => scene.stop());
}
