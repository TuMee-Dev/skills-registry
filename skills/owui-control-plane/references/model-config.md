# Model configuration

A model object: `{ id, name, base_model_id, params, meta, access_control }`.
`base_model_id` is the underlying model this one is built on.

## params — inference settings (free-form; passed through to the provider)

- `system` — the system prompt (string).
- `reasoning_effort` — `"low"` / `"medium"` / `"high"` (some providers also accept
  `"minimal"` / `"none"`). **For mechanical generation (diagrams, formatting,
  extraction) set `"low"`.** High reasoning makes models over-deliberate and
  over-call tools; low was ~25× faster (≈30s vs many minutes) with identical output.
  Leave unset to use the provider default (often high).
- `temperature`, `top_p`, `max_tokens`, … — standard, optional.

## meta

- `description` — string.
- `toolIds` — list of tool ids the model gets by default, e.g. `["skill_runner"]`.
- `capabilities` — feature flags (below).
- `builtinTools` — builtin category overrides (below).
- `suggestion_prompts`, `tags`, `knowledge`, `profile_image_url` — optional.

## Capability gating — the TWO dicts (get this right)

Open WebUI gates built-in tools through **two separate dicts, both default true**.

### `meta.capabilities` — feature flags

- **`builtin_tools`** — the MASTER switch. If false, the model gets **no** builtins
  at all (no time, web search, memory, image gen, code interpreter). Must be `true`
  to have any of them.
- `web_search`, `image_generation`, `code_interpreter`, `memory` — each of these
  **also** needs its matching per-chat feature toggle to actually fire; the
  capability just makes that toggle available in the composer.
- `vision`, `file_upload`, `file_context` — input handling.
- `citations`, `status_updates` — UX only; harmless to leave on.

### `meta.builtinTools` — category overrides (default true)

Gates categories that have **no** capability flag:

- `time` — `get_current_timestamp` / `calculate_timestamp` (dates for gantt/timeline).
- `notes` — `write_note` etc. **Turn OFF on generation models** so output can never
  be routed into a note instead of the reply.
- `knowledge`, `chats`, `subagents` — extra tools most task models don't need.

### Effective gating

- **time**: `capabilities.builtin_tools` (master) AND `builtinTools.time`.
- **notes (write_note)**: `builtinTools.notes` AND global notes config AND permission.
- **web_search / memory**: master AND `capabilities.<x>` AND `builtinTools.<x>` AND
  the per-chat feature toggle.
- **image_generation / code_interpreter**: master AND `capabilities.<x>` AND the
  per-chat feature toggle.

### Recipe: only time + web_search + memory (nothing else)

```json
"capabilities": {
  "builtin_tools": true, "web_search": true, "memory": true,
  "citations": true, "status_updates": true,
  "vision": false, "file_upload": false, "file_context": false,
  "image_generation": false, "code_interpreter": false, "terminal": false
},
"builtinTools": { "notes": false, "knowledge": false, "chats": false, "subagents": false }
```

(`time` stays on because `builtinTools.time` defaults true and isn't overridden.)

## Access

Models are user-scoped: created models are owned by the calling user. Making a
model **public / shared** requires admin — Open WebUI enforces this.
