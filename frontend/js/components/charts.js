import { SEVERITIES, SEVERITY_LABEL } from '../config.js';
import { h, s } from '../utils/dom.js';
import { countUp, total } from '../utils/format.js';

const RADIUS = 46;
const CIRC = 2 * Math.PI * RADIUS;

export function donut(counts, label = 'findings') {
  const sum = total(counts);
  const svg = s('svg', { viewBox: '0 0 120 120', class: 'donut-svg', role: 'img', 'aria-label': `${sum} ${label}` },
    s('circle', { cx: 60, cy: 60, r: RADIUS, class: 'donut-track' }));
  let offset = 0;
  const segments = [];
  for (const sev of SEVERITIES) {
    if (!counts[sev]) continue;
    const length = (counts[sev] / sum) * CIRC;
    const seg = s('circle', { cx: 60, cy: 60, r: RADIUS, class: `donut-seg sev-${sev}`, 'stroke-dasharray': `0 ${CIRC}`,
      'stroke-dashoffset': -offset, transform: 'rotate(-90 60 60)' });
    segments.push([seg, length]);
    svg.append(seg);
    offset += length;
  }
  requestAnimationFrame(() => requestAnimationFrame(() =>
    segments.forEach(([seg, length]) => seg.setAttribute('stroke-dasharray', `${Math.max(length - 2, 0.5)} ${CIRC}`))));
  const number = h('strong', { text: '0' });
  countUp(number, sum);
  const legend = h('ul', { class: 'legend' }, SEVERITIES.filter((k) => counts[k]).map((k) =>
    h('li', {}, h('i', { class: `swatch sev-${k}` }), `${SEVERITY_LABEL[k]} `, h('b', { text: counts[k] }))));
  return h('div', { class: 'donut' },
    h('div', { class: 'donut-chart' }, svg, h('div', { class: 'donut-center' }, number, h('span', { text: label }))),
    sum ? legend : h('p', { class: 'muted', text: 'Nothing found yet.' }));
}

export function sparkline(points) {
  if (points.length < 2) return h('p', { class: 'muted', text: 'Run two or more scans to see a trend.' });
  const w = 260; const hgt = 70; const pad = 6;
  const max = Math.max(...points.map((p) => p.total), 1);
  const xy = points.map((p, i) => [pad + (i * (w - pad * 2)) / (points.length - 1), hgt - pad - (p.total / max) * (hgt - pad * 2)]);
  const line = xy.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join(' ');
  const area = `${line} L${xy.at(-1)[0]} ${hgt} L${xy[0][0]} ${hgt} Z`;
  return s('svg', { viewBox: `0 0 ${w} ${hgt}`, class: 'sparkline', role: 'img', 'aria-label': 'Findings per scan' },
    s('defs', {}, s('linearGradient', { id: 'spark-fill', x1: 0, y1: 0, x2: 0, y2: 1 },
      s('stop', { offset: '0%', 'stop-color': '#FFC900', 'stop-opacity': 0.35 }), s('stop', { offset: '100%', 'stop-color': '#FFC900', 'stop-opacity': 0 }))),
    s('path', { d: area, fill: 'url(#spark-fill)' }),
    s('path', { d: line, class: 'spark-line', pathLength: 1 }),
    xy.map(([x, y]) => s('circle', { cx: x, cy: y, r: 2.6, class: 'spark-dot' })));
}
