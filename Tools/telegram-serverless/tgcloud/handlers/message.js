import { api } from 'sdk';
import { showApkStats } from '../lib/release-stats.js';
import { releaseChannelId, operatorUserId } from '../lib/release-config.js';

export default async function (message) {
  // Native Serverless Telegram update; no public webhook and no channel broadcasts.
  if (!Number.isSafeInteger(releaseChannelId) || !String(releaseChannelId).startsWith('-100')
      || !Number.isSafeInteger(operatorUserId) || operatorUserId <= 0
      || message.chat?.type !== 'private' || message.from?.id !== operatorUserId
      || !/^\/apk_(?:preflight|stats)(?:@comunidadtelebotsapkbot)?$/.test(message.text ?? '')) return;
  const me = await api.getMe({});
  const chat = await api.getChat({chat_id: releaseChannelId});
  if (me.username?.toLowerCase() !== 'comunidadtelebotsapkbot' || chat.type !== 'channel'
      || chat.id !== releaseChannelId) return;
  if (message.text.startsWith('/apk_stats')) {
    await showApkStats(message.chat.id, releaseChannelId);
    return;
  }
  const membership = await api.getChatMember({chat_id: releaseChannelId, user_id: me.id});
  const ready = membership.status === 'administrator' && membership.can_post_messages === true;
  await api.sendMessage({chat_id: message.chat.id,
    text: ready ? 'Bot y permiso de publicación verificados. No se ha publicado nada.'
      : 'El bot no tiene permiso de publicación en el canal configurado.'});
}
