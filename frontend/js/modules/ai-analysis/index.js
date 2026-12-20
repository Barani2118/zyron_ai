import { aiApi } from '../../api/ai-api.js';
import { findingsApi } from '../../api/findings-api.js';
import { scanApi } from '../../api/scan-api.js';
import { metaApi } from '../../api/meta-api.js';
import { severityBadge } from '../../components/badges.js';
import { copyButton, emptyState, guard, scanHeader, stagger } from '../../components/page.js';
import { scanTabs } from '../../components/scan-tabs.js';
import { toast } from '../../components/toast.js';
import { h, icon, mount } from '../../utils/dom.js';

export async function render({ root, params }) {
  const id = params[0];
  const [{ scan }, { settings }] = await Promise.all([scanApi.get(id), metaApi.settings()]);
  const holder = h('div', { class: 'ai-list' });
  const mode = h('p', { class: 'muted' }, icon('sparkles', 16),
    settings.gemini.configured ? ` Gemini (${settings.gemini.model}) is connected. Only a few lines of code around a finding are sent.` : ' No Gemini key is set, so the built-in offline library explains findings. Add GEMINI_API_KEY to .env to use Gemini.');

  async function load() {
    const { findings } = await findingsApi.list(id);
    const pending = findings.filter((f) => !f.ai_explanation).length;
    const explainAll = h('button', { class: 'btn btn-gold', type: 'button', disabled: pending ? null : true, onclick: async (event) => {
      const data = await guard(() => aiApi.explainAll(id), event.currentTarget);
      if (data) { toast(`Explained ${data.explained} finding(s).`, 'success'); load(); }
    } }, icon('sparkles', 18), pending ? `Explain the next ${Math.min(pending, settings.limits.explain_batch)}` : 'All explained');
    const cards = findings.filter((f) => f.ai_explanation).map((f) => h('article', { class: `card ai-card sev-${f.severity}` },
      h('header', {}, severityBadge(f.severity), h('h3', { text: f.title }), h('span', { class: 'finding-loc', text: f.location })),
      h('p', { text: f.ai_explanation }),
      h('div', { class: 'fix-head' }, h('h4', { text: 'Suggested fix' }), copyButton(() => f.ai_fix)),
      h('pre', { class: 'code fix', text: f.ai_fix }),
      h('p', { class: 'hint', text: `Written by ${f.ai_provider}. AI can be wrong: review it, test it, then approve it in Fix review.` })));
    mount(holder, h('div', { class: 'card ai-bar' }, h('div', {}, h('strong', { text: `${findings.length - pending} of ${findings.length} findings explained` }), mode), explainAll),
      ...stagger(cards.length ? cards : [emptyState('No explanations yet', 'Press the button to explain the most severe findings first.')]));
  }
  mount(root, ...stagger([scanHeader(scan), scanTabs(id, 'ai'), holder]));
  await load();
}
