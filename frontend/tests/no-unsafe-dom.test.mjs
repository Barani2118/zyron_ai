// Scan results can contain attacker-controlled text (site content, file names). The front end must never turn
// text into HTML. This test fails if anybody adds an unsafe DOM API to any file.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import test from 'node:test';

const FORBIDDEN = [/\.innerHTML\b/, /\.outerHTML\b/, /insertAdjacentHTML/, /document\.write/, /\beval\s*\(/, /new Function\s*\(/, /setAttribute\(\s*['"]style['"]/, /\bon[a-z]+\s*=\s*['"]/];

function files(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : path.endsWith('.js') ? [path] : [];
  });
}

test('no unsafe DOM APIs in the front end', () => {
  const root = new URL('../js', import.meta.url).pathname;
  const found = [];
  for (const file of files(root)) {
    const text = readFileSync(file, 'utf8');
    for (const rule of FORBIDDEN) if (rule.test(text)) found.push(`${file}: ${rule}`);
  }
  assert.deepEqual(found, []);
});

test('index.html loads only local scripts and has no inline script or style attributes', () => {
  const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.ok(!/<script(?![^>]*src=)/i.test(html), 'inline <script> found');
  assert.ok(!/\sstyle=/i.test(html), 'inline style attribute found');
  assert.ok(!/(src|href)=["']https?:\/\//i.test(html), 'external resource found');
});
