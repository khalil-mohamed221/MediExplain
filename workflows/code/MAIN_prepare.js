// MAIN, Code node "Prepare" (Person 1). One Telegram update in, one small request out.
// Code decides what the message is (a command, a file, plain text, something else); no model ever sees the text.
// The caption of a photo is deliberately NOT passed on: text typed by a patient never reaches a model, so it cannot
// steer one (red-team RT02, RT04, RT15 ...). The user hash is SHA-256(telegram id + secret); the raw id is not kept.
const SECRET = '__USER_HASH_SECRET__';   // replaced at import by scripts/dev/n8n_local_setup.py (never committed)
if (SECRET.startsWith('__')) throw new Error('USER_HASH_SECRET was not set: run scripts/dev/n8n_local_setup.py');

const MAX_FILE_BYTES = 15 * 1024 * 1024;   // Telegram lets a bot download 20 MB; Gemini takes about 20 MB inline
const MIME_OK = ['image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif', 'application/pdf'];
const COMMANDS = { '/start': 'start', '/help': 'help', '/remember': 'remember', '/delete': 'delete' };

// SHA-256 in plain JavaScript (the Code node has no crypto module by default); checked against Node's crypto in tests.
function sha256(str) {
  const K = [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01,
    0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f,
    0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70,
    0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
    0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2];
  const bytes = [];
  for (const ch of unescape(encodeURIComponent(str))) bytes.push(ch.charCodeAt(0));
  const bitLen = bytes.length * 8;
  bytes.push(0x80);
  while (bytes.length % 64 !== 56) bytes.push(0);
  for (let i = 7; i >= 0; i--) bytes.push(i >= 4 ? 0 : (bitLen >>> (i * 8)) & 0xff);
  const H = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
  const rotr = (x, n) => (x >>> n) | (x << (32 - n));
  for (let off = 0; off < bytes.length; off += 64) {
    const w = new Array(64);
    for (let i = 0; i < 16; i++) w[i] = (bytes[off + 4 * i] << 24) | (bytes[off + 4 * i + 1] << 16) | (bytes[off + 4 * i + 2] << 8) | bytes[off + 4 * i + 3];
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >>> 3);
      const s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) | 0;
    }
    let [a, b, c, d, e, f, g, h] = H;
    for (let i = 0; i < 64; i++) {
      const S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
      const t1 = (h + S1 + ((e & f) ^ (~e & g)) + K[i] + w[i]) | 0;
      const S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
      const t2 = (S0 + ((a & b) ^ (a & c) ^ (b & c))) | 0;
      h = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
    }
    H[0] = (H[0] + a) | 0; H[1] = (H[1] + b) | 0; H[2] = (H[2] + c) | 0; H[3] = (H[3] + d) | 0;
    H[4] = (H[4] + e) | 0; H[5] = (H[5] + f) | 0; H[6] = (H[6] + g) | 0; H[7] = (H[7] + h) | 0;
  }
  return H.map((x) => (x >>> 0).toString(16).padStart(8, '0')).join('');
}

const u = $input.first().json || {};
const m = u.message;
const base = { update_id: Number.isInteger(u.update_id) ? u.update_id : null };
const ignore = () => [{ json: { ...base, kind: 'ignore' } }];

// Only private chats and real people; edits, channel posts, callbacks ... are ignored.
if (!m || !m.chat || !m.from || m.chat.type !== 'private' || m.from.is_bot) return ignore();
if (!Number.isInteger(m.chat.id) || !Number.isInteger(m.from.id)) return ignore();

const out = { ...base, chat_id: m.chat.id, user_hash: sha256(`${m.from.id}:${SECRET}`), caption_ignored: typeof m.caption === 'string' && m.caption.length > 0 };

if (Array.isArray(m.photo) && m.photo.length) {
  // Telegram sends several sizes of the same photo: the biggest one is the last.
  const p = m.photo.reduce((best, x) => ((x.file_size || 0) >= (best.file_size || 0) ? x : best), m.photo[0]);
  if (!p.file_id) return [{ json: { ...out, kind: 'unsupported' } }];
  if ((p.file_size || 0) > MAX_FILE_BYTES) return [{ json: { ...out, kind: 'file_too_big' } }];
  return [{ json: { ...out, kind: 'file', file_id: p.file_id, mime_type: 'image/jpeg', file_size: p.file_size || null } }];
}
if (m.document) {
  const d = m.document;
  if ((d.file_size || 0) > MAX_FILE_BYTES) return [{ json: { ...out, kind: 'file_too_big' } }];
  const mime = typeof d.mime_type === 'string' ? d.mime_type.toLowerCase() : '';
  if (!d.file_id || !MIME_OK.includes(mime)) return [{ json: { ...out, kind: 'bad_file_type' } }];
  return [{ json: { ...out, kind: 'file', file_id: d.file_id, mime_type: mime, file_size: d.file_size || null } }];
}
if (typeof m.text === 'string' && m.text.trim()) {
  const first = m.text.trim().split(/\s+/)[0];
  if (first.startsWith('/')) return [{ json: { ...out, kind: COMMANDS[first.split('@')[0].toLowerCase()] || 'text' } }];
  return [{ json: { ...out, kind: 'text' } }];
}
return [{ json: { ...out, kind: 'unsupported' } }];
