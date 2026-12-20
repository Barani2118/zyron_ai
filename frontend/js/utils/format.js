export function formatDate(text) {
  if (!text) return '';
  const date = new Date(String(text).replace(' ', 'T'));
  if (Number.isNaN(date.getTime())) return String(text);
  return date.toLocaleString(undefined, { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
}

export function plural(n, word) {
  return `${n} ${word}${n === 1 ? '' : 's'}`;
}

export function total(counts) {
  return Object.values(counts || {}).reduce((a, b) => a + b, 0);
}

export function clamp(n, min, max) {
  return Math.min(max, Math.max(min, n));
}

export function countUp(el, to, ms = 900) {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || to === 0) { el.textContent = String(to); return; }
  const start = performance.now();
  const step = (now) => {
    const t = clamp((now - start) / ms, 0, 1);
    el.textContent = String(Math.round(to * (1 - Math.pow(1 - t, 3))));
    if (t < 1 && el.isConnected) requestAnimationFrame(step);
    else el.textContent = String(to);
  };
  requestAnimationFrame(step);
}

export function repoLooksValid(value) {
  return /^(https:\/\/)?github\.com\/[A-Za-z0-9_.-]{1,100}\/[A-Za-z0-9_.-]{1,100}(\.git)?\/?$/.test((value || '').trim());
}
