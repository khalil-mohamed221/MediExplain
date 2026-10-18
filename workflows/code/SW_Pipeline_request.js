// SW_Pipeline, Code node "Request" (Person 1). The one entry point for everything the patient can do.
// Input: {kind, user_hash?, mime_type?} from MAIN, plus the downloaded file as binary property "data" when kind is "file".
// Code checks that a file really is attached (the Reader's `legibility` is not a safety signal, docs/PROJECT_GUIDE.md Part B section 5.8).
const j = $input.first().json || {};
const binary = $input.first().binary || {};
const KINDS = ['file', 'start', 'help', 'remember', 'delete', 'text', 'unsupported', 'file_too_big', 'bad_file_type'];
const MIME_OK = ['image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif', 'application/pdf'];

let kind = KINDS.includes(j.kind) ? j.kind : 'unsupported';
const user_hash = typeof j.user_hash === 'string' && /^[A-Za-z0-9_-]{6,128}$/.test(j.user_hash) ? j.user_hash : null;
// Commands that touch the database need a user: without a valid hash they cannot run.
if ((kind === 'remember' || kind === 'delete') && !user_hash) kind = 'unsupported';

let out = null;
if (kind === 'file') {
  const f = binary.data;
  const declared = typeof j.mime_type === 'string' ? j.mime_type.toLowerCase() : '';
  if (!f) kind = 'download_failed';
  else if (MIME_OK.includes(String(f.mimeType || '').toLowerCase())) out = binary;
  else if (MIME_OK.includes(declared)) out = { ...binary, data: { ...f, mimeType: declared } };   // the download lost the type
  else kind = 'bad_file_type';
}

const result = { json: { kind, user_hash, doc_date: new Date().toISOString().slice(0, 10) } };
if (kind === 'file') result.binary = out;
return [result];
