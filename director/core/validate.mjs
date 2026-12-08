// Minimal JSON-Schema subset validator (type, properties, required,
// additionalProperties:false, enum, items, minimum, maximum, minLength,
// maxLength, pattern). Dependency-free on purpose: tool contracts must be
// checkable anywhere Node runs.

export function validate(schema, value, path = '$') {
  const errors = [];
  check(schema, value, path, errors);
  return { ok: errors.length === 0, errors };
}

function typeOf(v) {
  if (v === null) return 'null';
  if (Array.isArray(v)) return 'array';
  if (Number.isInteger(v)) return 'integer';
  return typeof v;
}

function check(s, v, p, errors) {
  if (!s) return;
  if (s.type) {
    const types = Array.isArray(s.type) ? s.type : [s.type];
    const t = typeOf(v);
    const ok = types.some((x) => x === t || (x === 'number' && t === 'integer'));
    if (!ok) { errors.push(`${p}: expected ${types.join('|')}, got ${t}`); return; }
  }
  if (s.enum && !s.enum.includes(v)) errors.push(`${p}: must be one of ${JSON.stringify(s.enum)}`);
  if (typeof v === 'string') {
    if (s.minLength != null && v.length < s.minLength) errors.push(`${p}: shorter than ${s.minLength}`);
    if (s.maxLength != null && v.length > s.maxLength) errors.push(`${p}: longer than ${s.maxLength}`);
    if (s.pattern && !new RegExp(s.pattern).test(v)) errors.push(`${p}: does not match ${s.pattern}`);
  }
  if (typeof v === 'number') {
    if (s.minimum != null && v < s.minimum) errors.push(`${p}: below minimum ${s.minimum}`);
    if (s.maximum != null && v > s.maximum) errors.push(`${p}: above maximum ${s.maximum}`);
  }
  if (Array.isArray(v)) {
    if (s.maxItems != null && v.length > s.maxItems) errors.push(`${p}: more than ${s.maxItems} items`);
    if (s.items) v.forEach((x, i) => check(s.items, x, `${p}[${i}]`, errors));
  }
  if (typeOf(v) === 'object') {
    for (const r of s.required || []) if (!(r in v)) errors.push(`${p}.${r}: required`);
    for (const [k, x] of Object.entries(v)) {
      if (s.properties && s.properties[k]) check(s.properties[k], x, `${p}.${k}`, errors);
      else if (s.additionalProperties === false) errors.push(`${p}.${k}: unexpected property`);
      else if (typeof s.additionalProperties === 'object') check(s.additionalProperties, x, `${p}.${k}`, errors);
    }
  }
}
