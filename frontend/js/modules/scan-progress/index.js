import { scanApi } from '../../api/scan-api.js';
import { POLL_MS } from '../../config.js';
import { statusPill } from '../../components/badges.js';
import { createScene } from '../../components/scene3d.js';
import { h, icon, mount, s } from '../../utils/dom.js';
import { formatDate, plural, total } from '../../utils/format.js';

const RADIUS = 70;
const CIRC = 2 * Math.PI * RADIUS;

export async function render({ root, params, onCleanup, isCurrent }) {
  const id = params[0];
  const canvas = h('canvas', { class: 'progress-canvas', 'aria-hidden': 'true' });
  const arc = s('circle', { cx: 80, cy: 80, r: RADIUS, class: 'ring-fill', 'stroke-dasharray': `0 ${CIRC}`, transform: 'rotate(-90 80 80)' });
  const percent = h('strong', { text: '0%' });
  const stage = h('p', { class: 'stage', text: 'Starting…' });
  const events = h('ol', { class: 'timeline', 'aria-live': 'polite' });
  const title = h('h1', { class: 'serif', text: 'Scanning…' });
  const meta = h('p', { class: 'muted' });
  const pill = h('span');
  const result = h('div', { class: 'progress-result' });
  let shown = 0;
  let timer = 0;
  let stopped = false;

  mount(root, h('div', { class: 'progress-page' },
    h('section', { class: 'card progress-hero' }, canvas,
      h('div', { class: 'progress-copy' }, h('div', { class: 'title-row' }, title, pill), meta, stage, result)),
    h('section', { class: 'card ring-card' },
      s('svg', { viewBox: '0 0 160 160', class: 'ring', role: 'img', 'aria-label': 'Scan progress' }, s('circle', { cx: 80, cy: 80, r: RADIUS, class: 'ring-track' }), arc),
      h('div', { class: 'ring-center' }, percent, h('span', { class: 'muted', text: 'complete' }))),
    h('section', { class: 'card' }, h('h2', { text: 'What is happening' }), events)));

  const scene = createScene(canvas, { scale: 0.3, offsetX: 0.3, speed: 2.6 });
  onCleanup(() => { stopped = true; clearTimeout(timer); scene.stop(); });

  async function poll() {
    if (stopped || !isCurrent()) return;
    let scan;
    try { scan = (await scanApi.get(id)).scan; } catch (err) { stage.textContent = err.message; timer = setTimeout(poll, POLL_MS * 2); return; }
    title.textContent = scan.label;
    meta.textContent = `Scan #${scan.id} · started ${formatDate(scan.created_at)}`;
    mount(pill, statusPill(scan.status));
    percent.textContent = `${scan.progress}%`;
    arc.setAttribute('stroke-dasharray', `${(scan.progress / 100) * CIRC} ${CIRC}`);
    stage.textContent = scan.stage;
    for (const event of scan.events.slice(shown)) events.append(h('li', {}, h('time', { text: event.at.slice(11) }), h('span', { text: event.message })));
    shown = scan.events.length;
    events.lastElementChild?.scrollIntoView({ block: 'nearest' });

    if (scan.status === 'done') {
      scene.setSpeed(0.6);
      const count = total(scan.severity);
      mount(result, h('p', { class: 'done-line' }, icon('check', 20), `Finished with ${plural(count, 'finding')}.`),
        scan.note ? h('div', { class: 'notes' }, scan.note.split('\n').filter(Boolean).map((line) => h('p', { class: 'note', text: line }))) : null,
        h('a', { class: 'btn btn-gold pulse', href: `#/scan/${scan.id}/findings` }, icon('list', 18), 'View findings'));
      return;
    }
    if (scan.status === 'failed') {
      scene.setSpeed(0.3);
      mount(result, h('p', { class: 'fail-line' }, icon('alert', 20), scan.note || 'The scan failed.'),
        h('a', { class: 'btn btn-ghost', href: '#/scan-center' }, 'Try again'));
      return;
    }
    timer = setTimeout(poll, POLL_MS);
  }
  poll();
}
