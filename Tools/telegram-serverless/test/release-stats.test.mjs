import assert from 'node:assert/strict';
import test from 'node:test';
import { collectDownloads, formatStats } from '../tgcloud/lib/release-stats-format.js';

test('counts APK assets only and excludes drafts', () => {
  const rows = [
    { draft: false, assets: [{ name: 'app.apk', download_count: 7 }, { name: 'notes.zip', download_count: 999 }] },
    { draft: true, assets: [{ name: 'draft.apk', download_count: 100 }] },
  ];
  assert.deepEqual(collectDownloads(rows), { apks: 1, downloads: 7 });
});

test('missing sources are not reported as zero', () => {
  assert.match(formatStats(null, null), /Registro no disponible/);
  assert.match(formatStats(null, null), /datos no disponibles/);
  assert.doesNotMatch(formatStats(null, null), /rc: 0/);
});

test('distinguishes publication counts from downloads and ignores unknown rows', () => {
  const output = formatStats([{ stage: 'rc', kind: 'verified', n: 2 },
    { stage: 'rc', kind: 'posted', n: 1 }, { stage: 'fake', kind: 'posted', n: 9 }], { apks: 1, downloads: 3 });
  assert.match(output, /rc: 2 \/ 0 \/ 1/);
  assert.match(output, /3 descargas/);
  assert.doesNotMatch(output, /fake/);
});

test('rejects invalid counts instead of inventing a total', () => {
  assert.throws(() => collectDownloads([{ draft: false, assets: [{ name: 'a.apk', download_count: -1 }] }]));
});
