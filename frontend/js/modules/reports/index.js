import { reportsApi } from '../../api/reports-api.js';
import { scanApi } from '../../api/scan-api.js';
import { severityBadge } from '../../components/badges.js';
import { donut } from '../../components/charts.js';
import { scanHeader, stagger } from '../../components/page.js';
import { scanTabs } from '../../components/scan-tabs.js';
import { KIND_LABEL } from '../../config.js';
import { h, icon, mount } from '../../utils/dom.js';
import { formatDate, total } from '../../utils/format.js';

export async function render({ root, params }) {
  const id = params[0];
  const [{ scan }, { report }] = await Promise.all([scanApi.get(id), reportsApi.get(id)]);
  const c = report.comparison;
  mount(root, ...stagger([
    h('div', { class: 'noprint' }, scanHeader(scan), scanTabs(id, 'report')),
    h('div', { class: 'report-actions noprint' },
      h('button', { class: 'btn btn-gold', type: 'button', onclick: () => window.print() }, icon('file', 18), 'Print / save as PDF'),
      h('a', { class: 'btn btn-ghost', href: reportsApi.markdownUrl(id), download: '' }, icon('download', 18), 'Download Markdown')),
    h('article', { class: 'card report' },
      h('header', { class: 'report-head' }, h('div', {}, h('p', { class: 'eyebrow', text: 'Zyron-AI security report' }), h('h1', { class: 'serif', text: scan.label }),
        h('p', { class: 'muted', text: `Scan #${scan.id} · ${KIND_LABEL[scan.kind]} · ${formatDate(scan.created_at)} · generated ${formatDate(report.generated_at)}` })), donut(report.summary)),
      c ? h('section', {}, h('h2', { text: `Before and after (scan #${c.parent_id})` }),
        h('p', { text: `${c.before} findings before, ${c.after} now. ${c.passed} approved fix(es) passed the re-test, ${c.failed} failed, ${c.new_issues} new issue(s).` })) : null,
      h('section', {}, h('h2', { text: `Findings (${total(report.summary)})` }),
        report.findings.length ? h('table', { class: 'table' },
          h('thead', {}, h('tr', {}, ['Severity', 'Issue', 'Location', 'Tool', 'Decision', 'Re-test'].map((t) => h('th', { text: t })))),
          h('tbody', {}, report.findings.map((f) => h('tr', {}, h('td', {}, severityBadge(f.severity)), h('td', { text: f.title }), h('td', { class: 'wrap', text: f.location }),
            h('td', { text: f.source }), h('td', { text: f.decision }), h('td', { text: f.retest_result }))))) : h('p', { class: 'muted', text: 'No findings.' })),
      h('section', {}, h('h2', { text: 'Approved fixes' }),
        report.approved.length ? report.approved.map((f) => h('div', { class: 'report-fix' }, h('h3', { text: f.title }), h('p', { class: 'muted', text: `${f.location} · re-test: ${f.retest_result}` }),
          h('p', { text: f.ai_explanation }), h('pre', { class: 'code fix', text: f.ai_fix }))) : h('p', { class: 'muted', text: 'None yet.' })),
      h('section', {}, h('h2', { text: 'Limitations' }), h('p', { text: report.limitations })))]));
}
