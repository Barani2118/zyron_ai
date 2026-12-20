import assert from 'node:assert/strict';
import test from 'node:test';
import { clamp, formatDate, plural, repoLooksValid, total } from '../js/utils/format.js';

test('plural', () => {
  assert.equal(plural(1, 'finding'), '1 finding');
  assert.equal(plural(0, 'finding'), '0 findings');
  assert.equal(plural(5, 'scan'), '5 scans');
});

test('total and clamp', () => {
  assert.equal(total({ high: 2, low: 3 }), 5);
  assert.equal(total(undefined), 0);
  assert.equal(clamp(150, 0, 100), 100);
  assert.equal(clamp(-5, 0, 100), 0);
});

test('formatDate survives bad input', () => {
  assert.equal(formatDate(''), '');
  assert.equal(formatDate('not a date'), 'not a date');
  assert.ok(formatDate('2026-12-01 10:30:00').length > 4);
});

test('repoLooksValid accepts normal GitHub addresses only', () => {
  for (const ok of ['https://github.com/octocat/Hello-World', 'github.com/a/b.git', 'https://github.com/a_b/c.d-e/']) assert.ok(repoLooksValid(ok), ok);
  for (const bad of ['', 'https://gitlab.com/a/b', 'https://github.com/a', 'https://github.com/a/b;rm -rf /', '--upload-pack=x', 'http://github.com/a/b']) assert.ok(!repoLooksValid(bad), bad);
});
