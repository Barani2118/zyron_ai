import { fixApi } from '../../api/fix-api.js';
import { scanApi } from '../../api/scan-api.js';
import { guard, scanHeader, stagger } from '../../components/page.js';
import { scanTabs } from '../../components/scan-tabs.js';
import { h, icon, mount } from '../../utils/dom.js';
import { formatDate } from '../../utils/format.js';

export async function render({ root, params }) {
  const id = params[0];
  const [{ scan }, info] = await Promise.all([scanApi.get(id), fixApi.testStatus(id)]);
  const holder = h('div');

  function draw(state) {
    const latest = state.latest;
    mount(holder, h('section', { class: 'card' }, h('h2', { text: 'Run the project’s own tests' }),
      h('p', { class: 'muted', text: 'Runs the tests of a local project in a throw-away copy, so you can check that your fixes did not break anything.' }),
      state.allowed
        ? h('button', { class: 'btn btn-gold', type: 'button', onclick: async (event) => {
          const data = await guard(() => fixApi.runTests(id), event.currentTarget);
          if (data) draw({ ...state, latest: data.latest });
        } }, icon('flask', 18), 'Run tests')
        : h('div', { class: 'notice' }, icon('shield', 20), h('p', { text: state.reason }))),
      latest ? h('section', { class: 'card' },
        h('h2', {}, 'Last run ', h('span', { class: `pill test-${latest.status}`, text: latest.status })),
        h('p', { class: 'muted', text: formatDate(latest.created_at) }),
        h('pre', { class: 'code', text: latest.output || '(no output)' })) : null);
  }
  mount(root, ...stagger([scanHeader(scan), scanTabs(id, 'testing'), holder]));
  draw(info);
}
