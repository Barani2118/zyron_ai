import { metaApi } from '../../api/meta-api.js';
import { pageHeader, stagger } from '../../components/page.js';
import { h, icon, mount } from '../../utils/dom.js';

const yesNo = (value) => h('span', { class: `pill ${value ? 'status-done' : 'status-failed'}`, text: value ? 'on' : 'off' });

export async function render({ root }) {
  const { settings: s } = await metaApi.settings();
  mount(root, pageHeader('Settings', 'What is installed and switched on. Change these in the .env file, then restart.'), ...stagger([
    h('section', { class: 'card' }, h('h2', { text: 'Scanners' }),
      h('ul', { class: 'tools' }, s.tools.map((t) => h('li', {}, h('span', { class: `tool-dot ${t.available ? 'ok' : 'off'}` }, icon(t.available ? 'check' : 'x', 14)),
        h('div', {}, h('strong', { text: t.name }), h('p', { class: 'muted', text: t.available ? t.note : `Not installed. ${t.note}` })))))),
    h('div', { class: 'grid-2' },
      h('section', { class: 'card' }, h('h2', { text: 'AI' }),
        h('p', {}, 'Gemini: ', yesNo(s.gemini.configured)), h('p', { class: 'muted', text: s.gemini.configured ? `Model: ${s.gemini.model}` : 'No key set. The offline library is used.' }),
        h('p', { class: 'muted', text: `Explains ${s.limits.explain_batch} findings per click to protect the free limit.` })),
      h('section', { class: 'card' }, h('h2', { text: 'Safety switches' }),
        h('p', {}, 'Scan a local folder: ', yesNo(s.flags.allow_local_folders)), h('p', {}, 'Run a project’s tests: ', yesNo(s.flags.allow_test_run)),
        h('p', {}, 'OWASP ZAP scan: ', yesNo(s.flags.enable_zap)), h('p', {}, 'Open registration: ', yesNo(s.flags.registration_open)))),
    h('section', { class: 'card' }, h('h2', { text: 'Websites that may be scanned' }),
      h('p', { class: 'chips' }, s.allowed_hosts.map((host) => h('span', { class: 'chip static', text: host }))),
      h('p', { class: 'hint', text: 'Add a host to ALLOWED_HOSTS in .env only if you own it or have written permission to test it.' }))]));
}
