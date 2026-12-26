import makeWASocket, { DisconnectReason, useMultiFileAuthState, fetchLatestBaileysVersion, downloadMediaMessage } from '@whiskeysockets/baileys';
import qrcode from 'qrcode-terminal';
import QRCode from 'qrcode';
import pino from 'pino';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const LOCAL_AI_DIR = path.resolve(__dirname, '..', 'local_ai');
const AUTH_DIR = path.join(LOCAL_AI_DIR, 'whatsapp_auth');
const INBOX_FILE = path.join(LOCAL_AI_DIR, 'whatsapp_sync_inbox.json');
const CONTACTS_FILE = path.join(LOCAL_AI_DIR, 'whatsapp_contacts.json');
const MEDIA_DIR = path.join(LOCAL_AI_DIR, 'whatsapp_media');
const QR_FILE = path.join(LOCAL_AI_DIR, 'whatsapp_qr.txt');
const QR_SVG = path.join(LOCAL_AI_DIR, 'whatsapp_qr.svg');

fs.mkdirSync(AUTH_DIR, { recursive: true });
fs.mkdirSync(MEDIA_DIR, { recursive: true });

const existing = fs.existsSync(INBOX_FILE)
  ? JSON.parse(fs.readFileSync(INBOX_FILE, 'utf8') || '[]')
  : [];
const byId = new Map(existing.map((m) => [m.msg_id, m]));
const savedContacts = fs.existsSync(CONTACTS_FILE)
  ? JSON.parse(fs.readFileSync(CONTACTS_FILE, 'utf8') || '{}')
  : {};
const contactNames = new Map(Object.entries(savedContacts));

function saveContactName(jid, name) {
  const cleanName = String(name || '').trim();
  if (!jid || !cleanName || /^\d+$/.test(cleanName)) return false;
  if (contactNames.get(jid) === cleanName) return false;
  contactNames.set(jid, cleanName);
  return true;
}

function registerContactObj(c) {
  const name = c?.name || c?.notify || c?.verifiedName || '';
  if (!name) return false;
  let changed = false;
  for (const key of [c.id, c.lid, c.jid]) {
    if (key && saveContactName(key, name)) changed = true;
  }
  return changed;
}

function flushBackfillNames() {
  let updated = 0;
  for (const [id, m] of byId.entries()) {
    const resolved = contactNames.get(m.chat_jid);
    if (resolved && m.chat_name !== resolved) {
      m.chat_name = resolved;
      if (m.direction === 'inbound' && /^\d+$/.test(String(m.sender_name || ''))) {
        m.sender_name = resolved;
      }
      byId.set(id, m);
      updated++;
    }
  }
  fs.writeFileSync(CONTACTS_FILE, JSON.stringify(Object.fromEntries(contactNames), null, 2), 'utf8');
  if (updated > 0) {
    const sorted = Array.from(byId.values()).sort((a, b) => b.ts - a.ts).slice(0, 2000);
    fs.writeFileSync(INBOX_FILE, JSON.stringify(sorted, null, 2), 'utf8');
  }
}

function extractText(msg) {
  const m = msg?.message;
  if (!m) return '';
  return (
    m.conversation ||
    m.extendedTextMessage?.text ||
    m.imageMessage?.caption ||
    m.videoMessage?.caption ||
    m.documentMessage?.caption ||
    (m.audioMessage ? '[Voice Note / Audio]' : '') ||
    ''
  ).trim();
}

async function maybeDownloadMedia(msg, msgId) {
  const m = msg?.message;
  if (!m) return { media_file: '', media_type: '' };
  let mediaType = '';
  let ext = '';
  if (m.imageMessage) { mediaType = 'image'; ext = '.jpg'; }
  else if (m.documentMessage) {
    mediaType = 'pdf';
    const fn = m.documentMessage.fileName || '';
    ext = path.extname(fn) || '.pdf';
  } else if (m.audioMessage) { mediaType = 'audio'; ext = '.ogg'; }
  if (!mediaType) return { media_file: '', media_type: '' };
  const safeId = String(msgId).replace(/[^a-zA-Z0-9_-]/g, '_').slice(0, 64);
  const fileName = `${safeId}${ext}`;
  const dest = path.join(MEDIA_DIR, fileName);
  if (fs.existsSync(dest)) return { media_file: fileName, media_type: mediaType };
  try {
    const buf = await downloadMediaMessage(msg, 'buffer', {});
    if (buf && buf.length > 0 && buf.length <= 15 * 1024 * 1024) {
      fs.writeFileSync(dest, buf);
      return { media_file: fileName, media_type: mediaType };
    }
  } catch (_) {}
  return { media_file: '', media_type: mediaType };
}

async function recordMessages(msgs, downloadMedia = false) {
  let added = 0;
  for (const msg of msgs || []) {
    const jid = msg?.key?.remoteJid || '';
    if (!jid || jid === 'status@broadcast' || jid.endsWith('@newsletter')) continue;
    const text = extractText(msg);
    const hasMedia = Boolean(msg?.message?.imageMessage || msg?.message?.documentMessage || msg?.message?.audioMessage);
    if (!text && !hasMedia) continue;
    const msgId = msg?.key?.id || `${jid}_${msg.messageTimestamp}`;
    const tsSec = Number(msg.messageTimestamp || 0) || Math.floor(Date.now() / 1000);
    const isoTime = new Date(tsSec * 1000).toISOString().replace('T', ' ').slice(0, 19);
    const altJid = msg?.key?.remoteJidAlt || msg?.key?.participantPn || '';
    const chatName = contactNames.get(jid) || (altJid ? contactNames.get(altJid) : '') || (!msg?.key?.fromMe && msg.pushName) || jid.split('@')[0];
    const prev = byId.get(msgId);
    let mediaInfo = { media_file: prev?.media_file || '', media_type: prev?.media_type || '' };
    if (downloadMedia && hasMedia && !mediaInfo.media_file) {
      mediaInfo = await maybeDownloadMedia(msg, msgId);
    }
    byId.set(msgId, {
      msg_id: msgId,
      chat_jid: jid,
      chat_name: chatName,
      sender_name: msg?.key?.fromMe ? 'Deven (Me)' : (msg.pushName || chatName),
      direction: msg?.key?.fromMe ? 'outbound' : 'inbound',
      ts: tsSec,
      iso_time: isoTime,
      body: text || `[${mediaInfo.media_type || 'Media'}]`,
      media_file: mediaInfo.media_file,
      media_type: mediaInfo.media_type,
    });
    added++;
  }
  if (added > 0) {
    const sorted = Array.from(byId.values()).sort((a, b) => b.ts - a.ts).slice(0, 2000);
    fs.writeFileSync(INBOX_FILE, JSON.stringify(sorted, null, 2), 'utf8');
  }
  return added;
}

const isFastMode = process.argv.includes('--fast');
const sendIdx = process.argv.indexOf('--send');
const sendJid = sendIdx !== -1 ? process.argv[sendIdx + 1] : '';
const sendText = sendIdx !== -1 ? process.argv.slice(sendIdx + 2).join(' ') : '';

async function startSync() {
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
  const { version } = await fetchLatestBaileysVersion();
  const sock = makeWASocket({
    version,
    auth: state,
    logger: pino({ level: 'silent' }),
    syncFullHistory: !sendJid,
    printQRInTerminal: false,
  });

  sock.ev.on('creds.update', saveCreds);

  sock.ev.on('contacts.upsert', (contacts) => {
    let changed = false;
    for (const c of contacts || []) {
      if (registerContactObj(c)) changed = true;
    }
    if (changed) flushBackfillNames();
  });

  sock.ev.on('contacts.update', (updates) => {
    let changed = false;
    for (const c of updates || []) {
      if (registerContactObj(c)) changed = true;
    }
    if (changed) flushBackfillNames();
  });

  sock.ev.on('messaging-history.set', async ({ chats, contacts, messages }) => {
    for (const c of contacts || []) {
      registerContactObj(c);
    }
    for (const ch of chats || []) {
      if (ch.id && ch.name) saveContactName(ch.id, ch.name);
      if (ch.lid && ch.name) saveContactName(ch.lid, ch.name);
    }
    const added = await recordMessages(messages, false);
    flushBackfillNames();
    console.log(`[WhatsApp Sync] History synced: ${added} messages saved (total ${byId.size}).`);
  });

  sock.ev.on('messages.upsert', async ({ messages }) => {
    const added = await recordMessages(messages, true);
    if (added > 0) {
      console.log(`[WhatsApp Sync] Captured ${added} message(s) (total ${byId.size}).`);
    }
  });

  sock.ev.on('connection.update', async (update) => {
    const { connection, lastDisconnect, qr } = update;
    if (qr) {
      fs.writeFileSync(QR_FILE, qr, 'utf8');
      await QRCode.toFile(QR_SVG, qr, { type: 'svg', margin: 3, width: 280 });
      console.log('\nScan this QR code in WhatsApp -> Linked Devices -> Link a Device:\n');
      qrcode.generate(qr, { small: true });
    }
    if (connection === 'open') {
      if (fs.existsSync(QR_FILE)) fs.unlinkSync(QR_FILE);
      if (fs.existsSync(QR_SVG)) fs.unlinkSync(QR_SVG);
      if (sendJid && sendText) {
        await sock.sendMessage(sendJid, { text: sendText });
        console.log(`[WhatsApp Send] Delivered to ${sendJid}`);
        process.exit(0);
      }
      const waitMs = isFastMode ? 4500 : 12000;
      console.log(`[WhatsApp Sync] Connected! Syncing for ${waitMs / 1000}s then exiting cleanly...`);
      setTimeout(() => {
        console.log(`[WhatsApp Sync] Done. Total stored messages: ${byId.size}`);
        process.exit(0);
      }, waitMs);
    }
    if (connection === 'close') {
      const code = lastDisconnect?.error?.output?.statusCode;
      if (code === DisconnectReason.restartRequired) {
        startSync();
      } else if (code === DisconnectReason.loggedOut) {
        console.error('[WhatsApp Sync] Logged out. Delete local_ai/whatsapp_auth and re-scan QR.');
        process.exit(1);
      } else {
        console.error('[WhatsApp Sync] Connection closed with code:', code);
        process.exit(1);
      }
    }
  });
}

startSync().catch((err) => {
  console.error('[WhatsApp Sync] Fatal:', err);
  process.exit(1);
});
