export const stages = ['alfa', 'beta', 'rc', 'stable'];
const statuses = ['verified', 'blocked', 'posted'];

export function collectDownloads(releases) {
  if (!Array.isArray(releases)) throw new TypeError('Invalid GitHub releases response');
  let apks = 0;
  let downloads = 0;
  for (const release of releases) {
    if (release.draft !== false || !Array.isArray(release.assets)) continue;
    for (const asset of release.assets) {
      if (typeof asset.name !== 'string' || !asset.name.toLowerCase().endsWith('.apk')) continue;
      if (!Number.isSafeInteger(asset.download_count) || asset.download_count < 0) {
        throw new TypeError('Invalid GitHub download count');
      }
      apks++;
      downloads += asset.download_count;
      if (!Number.isSafeInteger(downloads)) throw new TypeError('Download count overflow');
    }
  }
  return { apks, downloads };
}

export function formatStats(rows, github) {
  const values = Object.fromEntries(stages.map(stage =>
    [stage, Object.fromEntries(statuses.map(status => [status, 0]))]));
  for (const row of rows ?? []) {
    if (!stages.includes(row.stage) || !statuses.includes(row.kind) ||
        !Number.isSafeInteger(row.n) || row.n < 0) continue;
    values[row.stage][row.kind] = row.n;
  }
  const lines = ['APK · estadísticas', 'Registro Serverless del canal (verificadas / bloqueadas / publicadas):'];
  if (rows === null) lines.push('Registro no disponible; no se ha supuesto un cero.');
  else for (const stage of stages) {
    const { verified, blocked, posted } = values[stage];
    lines.push(stage + ': ' + verified + ' / ' + blocked + ' / ' + posted);
  }
  if (github === null) lines.push('GitHub Releases: datos no disponibles ahora.');
  else lines.push('GitHub Releases (hasta 10 recientes): ' + github.apks + ' APK y ' + github.downloads + ' descargas.');
  lines.push('Las descargas no son instalaciones ni vistas de Telegram.');
  return lines.join('\n');
}
