import { KIND_LABEL } from '../config.js';
import { h, icon } from '../utils/dom.js';
import { formatDate } from '../utils/format.js';
import { miniSeverityBars, statusPill } from './badges.js';
import { toast } from './toast.js';

export function stagger(nodes) {
  nodes.filter(Boolean).forEach((node, i) => { node.classList.add('reveal'); node.style.setProperty('--i', String(i)); });
  return nodes;
}

export function pageHeader(title, subtitle, ...actions) {
  return h('div', { class: 'page-header' },
    h('div', {}, h('h1', { text: title }), subtitle ? h('p', { class: 'muted', text: subtitle }) : null),
    actions.length ? h('div', { class: 'page-actions' }, actions) : null);
}

export function emptyState(title, text, action) {
  return h('div', { class: 'card empty' }, icon('shield', 42), h('h3', { text: title }), h('p', { class: 'muted', text }), action || null);
}

export function scanHeader(scan) {
  return h('div', { class: 'scan-header' },
    h('a', { class: 'back', href: '#/history' }, '← History'),
    h('div', { class: 'scan-title' },
      h('h1', {}, h('span', { class: 'serif', text: scan.label }), ' ', statusPill(scan.status)),
      h('p', { class: 'muted' }, `Scan #${scan.id} · ${KIND_LABEL[scan.kind] || scan.kind} · ${formatDate(scan.created_at)}`,
        scan.parent_scan_id ? h('span', {}, ' · re-scan of ', h('a', { href: `#/scan/${scan.parent_scan_id}/findings`, text: `#${scan.parent_scan_id}` })) : null)),
    miniSeverityBars(scan.severity));
}

export function copyButton(getText) {
  return h('button', { class: 'btn btn-ghost btn-sm', type: 'button', onclick: async () => {
    try { await navigator.clipboard.writeText(getText()); toast('Copied to the clipboard', 'success'); }
    catch { toast('Could not copy. Select the text and press Ctrl+C.', 'error'); }
  } }, icon('copy', 16), 'Copy');
}

export async function guard(task, button) {
  if (button) button.disabled = true;
  try { return await task(); }
  catch (error) { toast(error.message, 'error'); return null; }
  finally { if (button) button.disabled = false; }
}
