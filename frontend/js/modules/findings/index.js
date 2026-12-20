import { aiApi } from '../../api/ai-api.js';
import { findingsApi } from '../../api/findings-api.js';
import { scanApi } from '../../api/scan-api.js';
import { decisionPill, severityBadge } from '../../components/badges.js';
import { emptyState, guard, scanHeader, stagger } from '../../components/page.js';
import { scanTabs } from '../../components/scan-tabs.js';
import { SEVERITIES, SEVERITY_LABEL } from '../../config.js';
import { h, icon, mount } from '../../utils/dom.js';
import { plural } from '../../utils/format.js';

export async function render({ root, params, onCleanup }) {
  const id = params[0];
  const { scan } = await scanApi.get(id);
  const filters = { severity: '', source: '', decision: '', q: '' };
  const list = h('div', { class: 'finding-list' });
  const count = h('span', { class: 'muted' });
  const sourceSelect = h('select', { 'aria-label': 'Tool' }, h('option', { value: '', text: 'All tools' }));
  let timer = 0;
  onCleanup(() => clearTimeout(timer));

  function card(finding) {
    const body = h('div', { class: 'finding-body' });
    const wrap = h('details', { class: `finding sev-${finding.severity}`, id: `f${finding.id}`, open: ['critical', 'high'].includes(finding.severity) || null },
      h('summary', {}, severityBadge(finding.severity), h('span', { class: 'finding-title', text: finding.title }),
        h('span', { class: 'finding-loc', text: finding.location }), decisionPill(finding.decision),
        finding.retest_result !== 'not run' ? h('span', { class: `pill retest-${finding.retest_result}`, text: `re-test ${finding.retest_result}` }) : null),
      body);

    function drawBody() {
      const explain = h('button', { class: 'btn btn-gold btn-sm', type: 'button', onclick: async (event) => {
        const data = await guard(() => aiApi.explain(finding.id), event.currentTarget);
        if (data) { Object.assign(finding, data.finding); drawBody(); }
      } }, icon('sparkles', 16), 'Explain with AI');
      mount(body, h('p', { class: 'muted source', text: `Found by ${finding.source}` }), h('p', { text: finding.description }),
        finding.code_snippet ? h('pre', { class: 'code', 'aria-label': 'Code around the finding', text: finding.code_snippet }) : null,
        finding.ai_explanation
          ? h('div', { class: 'ai-box' }, h('h4', {}, icon('sparkles', 16), 'Explanation ', h('small', { text: `(${finding.ai_provider})` })), h('p', { text: finding.ai_explanation }),
            h('h4', { text: 'Suggested fix' }), h('pre', { class: 'code fix', text: finding.ai_fix }),
            h('a', { class: 'btn btn-ghost btn-sm', href: `#/scan/${id}/review` }, 'Go to fix review →'))
          : explain);
    }
    drawBody();
    return wrap;
  }

  async function load() {
    const data = await findingsApi.list(id, filters);
    if (sourceSelect.options.length === 1) data.sources.forEach((src) => sourceSelect.append(h('option', { value: src, text: src })));
    count.textContent = plural(data.findings.length, 'finding');
    mount(list, ...stagger(data.findings.length ? data.findings.slice(0, 200).map(card)
      : [emptyState('Nothing to show', filters.severity || filters.q || filters.source || filters.decision ? 'No findings match these filters.' : 'No findings. Remember that no scanner finds everything.')]));
  }

  const chips = h('div', { class: 'chips filter-chips', role: 'group', 'aria-label': 'Severity filter' },
    SEVERITIES.map((sev) => h('button', { type: 'button', class: `chip sev-${sev}`, 'aria-pressed': 'false', onclick: (event) => {
      const active = filters.severity === sev;
      filters.severity = active ? '' : sev;
      chips.querySelectorAll('.chip').forEach((c) => c.setAttribute('aria-pressed', 'false'));
      if (!active) event.currentTarget.setAttribute('aria-pressed', 'true');
      load();
    } }, `${SEVERITY_LABEL[sev]} ${scan.severity[sev] || 0}`)));
  sourceSelect.addEventListener('change', () => { filters.source = sourceSelect.value; load(); });
  const decisionSelect = h('select', { 'aria-label': 'Decision', onchange: (e) => { filters.decision = e.target.value; load(); } },
    ['', 'pending', 'approved', 'rejected'].map((v) => h('option', { value: v, text: v ? v : 'Any decision' })));
  const search = h('input', { type: 'search', placeholder: 'Search findings…', 'aria-label': 'Search', oninput: (e) => {
    clearTimeout(timer); timer = setTimeout(() => { filters.q = e.target.value.trim(); load(); }, 250); } });

  mount(root, ...stagger([scanHeader(scan), scanTabs(id, 'findings'),
    scan.note ? h('div', { class: 'notes' }, scan.note.split('\n').filter(Boolean).map((l) => h('p', { class: 'note', text: l }))) : null,
    h('div', { class: 'toolbar card' }, chips, h('div', { class: 'toolbar-row' }, search, sourceSelect, decisionSelect, count)), list]));
  await load();
}
