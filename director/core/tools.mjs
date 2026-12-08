// Structured tool registry. Every production capability is a named tool with
// an input schema, an output schema and a narrow implementation. The engine
// and any model-driven caller go through `call()`, which validates both sides
// and always returns a ToolResult envelope:
//   { ok, tool, status, data, artifacts, errors, evidence, durationMs }
import { validate } from './validate.mjs';
import { redact } from './redact.mjs';

export class ToolRegistry {
  constructor() { this.tools = new Map(); }

  register(def) {
    for (const k of ['name', 'description', 'input', 'output', 'run']) if (!def[k]) throw new Error(`tool ${def.name}: missing ${k}`);
    if (this.tools.has(def.name)) throw new Error(`tool already registered: ${def.name}`);
    this.tools.set(def.name, def);
  }

  describe() {
    return [...this.tools.values()].map(({ name, description, input, output, sideEffects }) => ({ name, description, input, output, sideEffects: sideEffects || 'none' }));
  }

  async call(name, args, ctx = {}) {
    const t0 = Date.now();
    const def = this.tools.get(name);
    const envelope = (status, extra) => redact({ ok: status === 'ok', tool: name, status, data: null, artifacts: [], errors: [], evidence: [], durationMs: Date.now() - t0, ...extra });
    if (!def) return envelope('invalid_tool', { errors: [`unknown tool: ${name}`] });
    const vin = validate(def.input, args ?? {});
    if (!vin.ok) return envelope('invalid_arguments', { errors: vin.errors });
    let res;
    try {
      res = await def.run(args ?? {}, ctx);
    } catch (e) {
      return envelope(e.code === 'TIMEOUT' ? 'timeout' : 'error', { errors: [String(e.message || e).slice(0, 2000)] });
    }
    const status = res.status || 'ok';
    if (status === 'ok') {
      const vout = validate(def.output, res.data ?? {});
      if (!vout.ok) return envelope('invalid_output', { errors: vout.errors.map((x) => `output ${x}`) });
    }
    return (envelope(status, { data: res.data ?? null, artifacts: res.artifacts || [], errors: res.errors || [], evidence: res.evidence || [] }));
  }
}
