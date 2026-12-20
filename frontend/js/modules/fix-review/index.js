import { aiApi } from '../../api/ai-api.js';
import { findingsApi } from '../../api/findings-api.js';
import { fixApi } from '../../api/fix-api.js';
import { scanApi } from '../../api/scan-api.js';
import { decisionPill, severityBadge } from '../../components/badges.js';
import { emptyState, guard, scanHeader, stagger } from '../../components/page.js';
import { scanTabs } from '../../components/scan-tabs.js';
import { toast } from '../../components/toast.js';
import { h, icon, mount } from '../../utils/dom.js';

export async function render({ root, params }) {
  const id = params[0];
  const { scan } = await scanApi.get(id);
  const holder = h('div', { class: 'review-list' });
  const summary = h('div', { class: 'review-summary card' });

  async function load() {
    const { findings } = await findingsApi.list(id);
    const counts = { pending: 0, approved: 0, rejected: 0 };
    findings.forEach((f) => { counts[f.decision] += 1; });
    mount(summary,
      ...['approved', 'rejected', 'pending'].map((k) => h('div', { class: `rs ${k}` }, h('strong', { text: counts[k] }), h('span', { class: 'muted', text: k }))),
      h('a', { class: `btn btn-gold${counts.approved ? '' : ' disabled'}`, href: counts.approved ? fixApi.exportUrl(id) : null, 'aria-disabled': counts.approved ? null : 'true', download: '' },
        icon('download', 18), 'Download approved fixes'));

    const decide = async (finding, decision, button) => {
      const data = await guard(() => fixApi.decide(finding.id, decision), button);
      if (data) { toast(decision === 'approved' ? 'Fix approved' : decision === 'rejected' ? 'Fix rejected' : 'Back to pending', 'success'); load(); }
    };
    const cards = findings.map((f) => h('article', { class: `card review-card sev-${f.severity} decision-${f.decision}` },
      h('header', {}, severityBadge(f.severity), h('h3', { text: f.title }), decisionPill(f.decision)),
      h('p', { class: 'finding-loc', text: f.location }),
      f.ai_fix
        ? h('div', { class: 'compare' },
          h('div', {}, h('h4', { text: 'Problem' }), f.code_snippet ? h('pre', { class: 'code before', text: f.code_snippet }) : h('p', { class: 'muted', text: f.description })),
          h('div', {}, h('h4', { text: 'Suggested fix' }), h('pre', { class: 'code fix', text: f.ai_fix })))
        : h('p', { class: 'muted', text: 'This finding has no suggested fix yet.' }),
      h('div', { class: 'actions' },
        f.ai_fix
          ? [h('button', { class: 'btn btn-gold btn-sm', type: 'button', disabled: f.decision === 'approved' || null, onclick: (e) => decide(f, 'approved', e.currentTarget) }, icon('check', 16), 'Approve'),
            h('button', { class: 'btn btn-danger btn-sm', type: 'button', disabled: f.decision === 'rejected' || null, onclick: (e) => decide(f, 'rejected', e.currentTarget) }, icon('x', 16), 'Reject'),
            f.decision !== 'pending' ? h('button', { class: 'btn btn-ghost btn-sm', type: 'button', onclick: (e) => decide(f, 'pending', e.currentTarget) }, 'Undo') : null]
          : h('button', { class: 'btn btn-ghost btn-sm', type: 'button', onclick: async (e) => { if (await guard(() => aiApi.explain(f.id), e.currentTarget)) load(); } }, icon('sparkles', 16), 'Explain first'))));
    mount(holder, ...stagger(cards.length ? cards : [emptyState('Nothing to review', 'This scan has no findings.')]));
  }
  mount(root, ...stagger([scanHeader(scan), scanTabs(id, 'review'),
    h('p', { class: 'muted', text: 'You decide. Nothing is ever applied automatically: approved fixes are saved as a file for you to apply yourself.' }), summary, holder]));
  await load();
}
