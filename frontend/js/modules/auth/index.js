import { authApi } from '../../api/auth-api.js';
import { metaApi } from '../../api/meta-api.js';
import { createScene } from '../../components/scene3d.js';
import { toast } from '../../components/toast.js';
import { setState } from '../../state.js';
import { h, icon, mount } from '../../utils/dom.js';

export async function render({ root, navigate, onCleanup }) {
  let mode = 'login';
  let prefill = '';
  const canvas = h('canvas', { class: 'hero-canvas', 'aria-hidden': 'true' });
  const card = h('div', { class: 'auth-card tilt' });

  function buildForm() {
    const isLogin = mode === 'login';
    const error = h('p', { class: 'form-error', role: 'alert', hidden: true });
    const username = h('input', { id: 'username', name: 'username', autocomplete: 'username', required: true, minlength: 3, maxlength: 30, value: prefill });
    const password = h('input', { id: 'password', name: 'password', type: 'password', required: true, minlength: isLogin ? 1 : 8, autocomplete: isLogin ? 'current-password' : 'new-password' });
    const submit = h('button', { class: 'btn btn-gold btn-block', type: 'submit' }, isLogin ? 'Sign in' : 'Create account', icon('bolt', 18));
    const form = h('form', { class: 'form', novalidate: true, onsubmit: async (event) => {
      event.preventDefault();
      error.hidden = true;
      submit.disabled = true;
      try {
        if (isLogin) {
          const data = await authApi.login(username.value.trim(), password.value);
          setState({ user: data.user, csrf: data.csrf });
          try { setState({ unread: (await metaApi.notifications()).unread }); } catch { /* fine */ }
          navigate('/dashboard');
        } else {
          await authApi.register(username.value.trim(), password.value);
          toast('Account created. Please sign in.', 'success');
          prefill = username.value.trim();
          mode = 'login';
          draw();
        }
      } catch (err) {
        error.textContent = err.message;
        error.hidden = false;
        submit.disabled = false;
      }
    } },
      h('label', { for: 'username' }, 'Username'), username,
      h('label', { for: 'password' }, 'Password'), password,
      isLogin ? null : h('p', { class: 'hint', text: 'At least 8 characters. Your password is stored as a salted hash.' }),
      error, submit);
    return form;
  }

  function draw() {
    const isLogin = mode === 'login';
    const tabs = h('div', { class: 'tabs', role: 'tablist' },
      ['login', 'register'].map((key) => h('button', { type: 'button', role: 'tab', class: key === mode ? 'active' : '',
        'aria-selected': key === mode, onclick: () => { mode = key; draw(); } }, key === 'login' ? 'Sign in' : 'Register')));
    mount(card, h('img', { src: '/assets/icons/logo.svg', alt: '', width: 46, height: 46, class: 'auth-logo' }),
      h('h2', { class: 'serif', text: isLogin ? 'Welcome back' : 'Create your account' }),
      h('p', { class: 'muted', text: isLogin ? 'Sign in to continue to your scans.' : 'It takes ten seconds.' }), tabs, buildForm());
    card.querySelector('input')?.focus();
  }
  draw();

  mount(root, h('div', { class: 'auth-screen' },
    h('section', { class: 'auth-hero' }, canvas,
      h('div', { class: 'auth-hero-copy' },
        h('span', { class: 'eyebrow' }, icon('shield', 16), 'Continuous security monitoring'),
        h('h1', { class: 'serif' }, 'Find it.', h('br'), 'Understand it.', h('br'), h('em', { text: 'Fix it.' })),
        h('p', { class: 'lead', text: 'Zyron-AI scans your websites and source code, explains every weakness in plain English, and suggests safer fixes for you to review.' }),
        h('ul', { class: 'chips' }, ['Website checks', 'GitHub & ZIP scans', 'AI explanations', 'Re-test proof'].map((t) => h('li', { text: t }))))),
    h('section', { class: 'auth-panel' }, card,
      h('p', { class: 'fineprint', text: 'Scan only systems you own or are allowed to test.' }))));

  const scene = createScene(canvas, { scale: 0.27, offsetX: 0.13 });
  onCleanup(() => scene.stop());
}
