// Remove anything that looks like a credential before it reaches a log or a
// committed state file.
const KEY_NAMES = /(api[_-]?key|token|secret|password|authorization|cookie|credential)/i;
const VALUE_PATTERNS = [
  /sk-[A-Za-z0-9_-]{16,}/g, /sk-ant-[A-Za-z0-9_-]{16,}/g, /gh[pousr]_[A-Za-z0-9]{20,}/g,
  /ya29\.[A-Za-z0-9_-]{20,}/g, /AIza[0-9A-Za-z_-]{30,}/g, /Bearer\s+[A-Za-z0-9._-]{16,}/g,
];
export function redactString(s) {
  let out = s; for (const p of VALUE_PATTERNS) out = out.replace(p, '[REDACTED]'); return out;
}
export function redact(v, depth = 0) {
  if (depth > 20) return '[TRUNCATED]';
  if (typeof v === 'string') return redactString(v);
  if (Array.isArray(v)) return v.map((x) => redact(x, depth + 1));
  if (v && typeof v === 'object') {
    const o = {};
    for (const [k, x] of Object.entries(v)) o[k] = KEY_NAMES.test(k) && typeof x === 'string' ? '[REDACTED]' : redact(x, depth + 1);
    return o;
  }
  return v;
}
