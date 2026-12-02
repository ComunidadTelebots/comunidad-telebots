import { table, integer, text } from 'sdk/db';

// One verified outcome per channel, exact artifact, stage and event type.
// Only a future trusted publisher/QA ingestion path may write to this table.
export const apkReleaseEvents = table('telebots_apk_release_events', {
  key: text('event_key').primaryKey(),
  channelId: integer('channel_id').notNull(),
  sha256: text('apk_sha256').notNull(),
  stage: text('stage').notNull(),
  kind: text('kind').notNull(),
  messageId: integer('message_id'),
});
