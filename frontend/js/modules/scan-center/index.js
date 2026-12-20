import { githubApi } from '../../api/github-api.js';
import { metaApi } from '../../api/meta-api.js';
import { scanApi } from '../../api/scan-api.js';
import { guard, pageHeader, stagger } from '../../components/page.js';
import { h, icon, mount } from '../../utils/dom.js';

export async function render({ root, navigate }) {
  const { settings } = await metaApi.settings();
  const kinds = [
    ['website', 'Website', 'globe', 'Check headers, cookies, exposed files and risky inputs of a running site.'],
    ['repo', 'GitHub repo', 'branch', 'Download a public repository and scan its code and libraries.'],
    ['upload', 'ZIP upload', 'upload', `Upload a project as a ZIP (up to ${settings.limits.max_upload_mb} MB).`],
  ];
  if (settings.flags.allow_local_folders) kinds.push(['folder', 'Local folder', 'folder', 'Scan a project folder on this computer.']);
  let kind = 'website';
  const formHost = h('div', { class: 'scan-form' });
  const cards = h('div', { class: 'kind-grid' });

  function drawCards() {
    mount(cards, kinds.map(([key, label, glyph, text]) => h('button', { type: 'button', class: `kind tilt${key === kind ? ' selected' : ''}`,
      'aria-pressed': key === kind, onclick: () => { kind = key; drawCards(); drawForm(); } },
      h('span', { class: 'kind-icon' }, icon(glyph, 26)), h('strong', { text: label }), h('span', { class: 'muted', text: text }))));
  }

  function drawForm() {
    const error = h('p', { class: 'form-error', role: 'alert', hidden: true });
    const submit = h('button', { class: 'btn btn-gold', type: 'submit' }, icon('play', 18), 'Start scan');
    let input;
    let hint;
    if (kind === 'upload') {
      input = h('input', { id: 'target', type: 'file', accept: '.zip,application/zip', required: true });
      hint = 'The ZIP is unpacked safely, scanned, and deleted afterwards.';
    } else if (kind === 'website') {
      input = h('input', { id: 'target', type: 'text', placeholder: 'http://localhost:5000', required: true, autocomplete: 'off' });
      hint = `Allowed hosts: ${settings.allowed_hosts.join(', ')}. To test inputs directly, add a page with a parameter, for example http://localhost:5000/search?q=test`;
    } else if (kind === 'repo') {
      input = h('input', { id: 'target', type: 'text', placeholder: 'https://github.com/owner/repository', required: true, autocomplete: 'off' });
      hint = 'Public repositories only. No login or token is ever requested.';
    } else {
      input = h('input', { id: 'target', type: 'text', placeholder: 'C:\\Users\\you\\my-project', required: true, autocomplete: 'off' });
      hint = 'The full path of a project folder on this computer. It is only read, never changed.';
    }
    mount(formHost, h('form', { class: 'form card', novalidate: true, onsubmit: async (event) => {
      event.preventDefault();
      error.hidden = true;
      if (kind === 'repo' && !githubApi.looksValid(input.value)) { error.textContent = 'Enter a public GitHub address like https://github.com/owner/repository'; error.hidden = false; return; }
      if (kind === 'upload' && !input.files[0]) { error.textContent = 'Choose a ZIP file.'; error.hidden = false; return; }
      const data = await guard(async () => {
        try { return kind === 'upload' ? await scanApi.upload(input.files[0]) : await scanApi.create(kind, input.value.trim()); }
        catch (err) { error.textContent = err.message; error.hidden = false; return null; }
      }, submit);
      if (data) navigate(`/scan/${data.scan_id}/progress`);
    } }, h('label', { for: 'target', text: kinds.find((k) => k[0] === kind)[1] }), input, h('p', { class: 'hint', text: hint }), error, submit));
    input.focus();
  }

  drawCards();
  drawForm();
  mount(root, pageHeader('Scan center', 'Choose what to scan'), ...stagger([cards, formHost,
    h('p', { class: 'fineprint', text: 'Zyron-AI never attacks anything: website checks are ordinary requests with harmless test text, and code is only read.' })]));
}
