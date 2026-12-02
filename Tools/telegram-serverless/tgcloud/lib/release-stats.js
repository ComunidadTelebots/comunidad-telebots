import { count, eq } from 'sdk/db';
import { api, db, fetch } from 'sdk';
import { apkReleaseEvents } from '../schema.js';
import { collectDownloads, formatStats } from './release-stats-format.js';

const releasesUrl = 'https://api.github.com/repos/ComunidadTelebots/comunidad-telebots/releases?per_page=10';

export async function showApkStats(privateChatId, releaseChannelId) {
  let rows = null;
  let counts = null;
  try {
    rows = await db.select({ stage: apkReleaseEvents.stage, kind: apkReleaseEvents.kind, n: count() })
      .from(apkReleaseEvents).where(eq(apkReleaseEvents.channelId, releaseChannelId))
      .groupBy(apkReleaseEvents.stage, apkReleaseEvents.kind).all();
  } catch {
    // An unapplied migration is not a successful empty result.
  }
  try {
    const result = await fetch(releasesUrl, { headers: {
      Accept: 'application/vnd.github+json', 'User-Agent': 'ComunidadTelebotsApkBot',
    }});
    if (result.ok) counts = collectDownloads(await result.json());
  } catch {
    // Availability of the public GitHub API is independent of the native DB.
  }
  await api.sendMessage({ chat_id: privateChatId, text: formatStats(rows, counts) });
}
