import { metaApi } from '../../api/meta-api.js';
import { emptyState, pageHeader, stagger } from '../../components/page.js';
import { setState } from '../../state.js';
import { h, icon, mount } from '../../utils/dom.js';
import { formatDate } from '../../utils/format.js';

export async function render({ root }) {
  const data = await metaApi.notifications();
  const items = data.items.map((n) => h('li', { class: `note-item ${n.level}${n.is_read ? '' : ' unread'}` },
    h('span', { class: 'note-icon' }, icon(n.level === 'error' ? 'alert' : 'bolt', 18)),
    h('div', {}, n.scan_id ? h('a', { href: `#/scan/${n.scan_id}/${n.level === 'error' ? 'progress' : 'findings'}`, text: n.message }) : h('span', { text: n.message }),
      h('p', { class: 'muted', text: formatDate(n.created_at) }))));
  mount(root, pageHeader('Notifications', 'What happened while you were away',
    h('button', { class: 'btn btn-ghost', type: 'button', disabled: data.unread ? null : true, onclick: async (e) => {
      await metaApi.markNotificationsRead(); setState({ unread: 0 }); e.currentTarget.disabled = true;
      root.querySelectorAll('.unread').forEach((el) => el.classList.remove('unread'));
    } }, icon('check', 16), 'Mark all as read')),
  ...stagger([items.length ? h('ul', { class: 'card notes-list' }, items) : emptyState('All quiet', 'Scan results and problems will appear here.')]));
  if (data.unread) setState({ unread: data.unread });
}
